# -*- coding: utf-8 -*-
"""通用 NPZ 查看器：选任意 npz，列出全部数组，按条件分组并绘制散点。

启动：python npz_viewer.py [--port 8771]
浏览器：http://127.0.0.1:8771
只读，不修改任何被查看的文件，仅监听本机。
"""
import argparse
import csv
import io
import json
import math
import os
import queue
import sys
import threading
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

import numpy as np

# 程序目录 = 脚本所在目录。示例数据、文件对话框都相对它定位，
# 因此整个文件夹改名或搬到任意路径都能用。
HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(HERE, "sample", "sample_data.npz")
# 页面里只显示相对路径，避免把开发机上的绝对路径写进界面
SAMPLE_REL = "sample/sample_data.npz"
PAGE = 100
MAX_PLOT_POINTS = 5000
HOST = "127.0.0.1"
PORT = 8771

_PICK_Q = queue.Queue()
_PICK_RES = queue.Queue()
_PICK_BUSY = threading.Lock()
_LAST_DIR = ""  # 仅本次会话记住上次目录，不写盘


def fmt(v):
    if isinstance(v, (np.bool_, bool)):
        return "1" if v else "0"
    if isinstance(v, (np.complexfloating, complex)):
        return "%.6g%+.6gj" % (v.real, v.imag)
    if isinstance(v, (np.floating, float)):
        return "%.6g" % v
    if isinstance(v, (bytes, np.bytes_)):
        return bytes(v).decode("utf-8", "replace")
    return str(v)


def jd(obj):
    """严格 JSON：NaN/Inf 不是合法 JSON，交给调用点处理成 null。"""
    return json.dumps(obj, ensure_ascii=False, allow_nan=False)


def finite(v):
    try:
        x = float(v)
    except (TypeError, ValueError, OverflowError):
        return None
    return x if math.isfinite(x) else None


def csv_safe(s):
    """阻断表格软件的公式注入；负号保留，避免破坏负数。"""
    s = str(s)
    return "'" + s if s[:1] in ("=", "+", "@", "\t", "\r") else s


def csv_line(values):
    buf = io.StringIO(newline="")
    csv.writer(buf, lineterminator="\n").writerow([csv_safe(v) for v in values])
    return buf.getvalue().rstrip("\n")


def note_path(path):
    global _LAST_DIR
    try:
        d = os.path.dirname(os.path.abspath(path))
        if os.path.isdir(d):
            _LAST_DIR = d
    except Exception:
        pass


def resolve_path(raw):
    """相对路径按查看器目录解析，绝对路径原样使用。

    页面默认拿到 sample/sample_data.npz 这种相对路径，换机器也能打开。
    """
    p = os.path.expanduser(str(raw).strip())
    if not os.path.isabs(p):
        p = os.path.join(HERE, p)
    return os.path.normpath(p)


def match_value(arr, raw):
    """按文本或数值匹配列中的取值，兼容整数、小数与字符串标签。"""
    try:
        num = float(raw)
        if np.issubdtype(arr.dtype, np.number) and not np.iscomplexobj(arr):
            return np.abs(arr - num) < 1e-12
    except (TypeError, ValueError, OverflowError):
        pass
    return np.array([fmt(x) == raw for x in arr], dtype=bool)


def pick_in_main_thread():
    """Tk 必须在主线程创建，macOS 尤其如此。"""
    import_result = None
    try:
        import tkinter as tk
        from tkinter import filedialog
    except ImportError as ex:
        _PICK_RES.put({"error": "缺少 tkinter，请直接把路径粘贴到输入框（%s）" % ex})
        return
    root = None
    try:
        root = tk.Tk()
        root.withdraw()
        try:
            root.attributes("-topmost", True)
        except Exception:
            pass
        chosen = filedialog.askopenfilename(
            title="选择任意 npz 文件", initialdir=_LAST_DIR or HERE,
            filetypes=[("NPZ files", "*.npz"), ("All", "*.*")])
        _PICK_RES.put({"path": chosen or ""})
    except Exception as ex:
        _PICK_RES.put({"error": "无法打开文件对话框，请直接粘贴路径（%s）" % ex})
    finally:
        if root is not None:
            try:
                root.destroy()
            except Exception:
                pass


HTML = r"""<!doctype html><html lang="zh"><head><meta charset="utf-8">
<title>NPZ 查看器</title>
<meta name="referrer" content="no-referrer">
<style>
:root{--bg:#f4f6f9;--card:#fff;--ink:#1f2733;--muted:#64748b;--line:#e2e8f0;
--brand:#2563eb;--brand-soft:#eff6ff;--pass:#15803d;--fail:#dc2626;--radius:10px}
*{box-sizing:border-box}
body{font-family:"Segoe UI","Microsoft YaHei UI","Microsoft YaHei","PingFang SC",system-ui,sans-serif;
margin:0;padding:24px;color:var(--ink);background:var(--bg);font-size:15px;line-height:1.6}
.wrap{max-width:1180px;margin:0 auto}
header{margin-bottom:20px}
h1{font-size:22px;font-weight:600;margin:0 0 4px;letter-spacing:.3px}
h1 .dot{color:var(--brand)}
.sub{color:var(--muted);font-size:14px;margin-top:2px}
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);
padding:16px 18px;margin-bottom:16px}
.card h2{font-size:15px;font-weight:600;margin:0 0 12px;color:var(--ink);
display:flex;align-items:center;gap:8px}
.card h2 .n{display:inline-flex;align-items:center;justify-content:center;
width:20px;height:20px;border-radius:6px;background:var(--brand-soft);color:var(--brand);
font-size:12px;font-weight:600}
.row{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
label{color:var(--muted);font-size:13px}
button{font:inherit;font-size:14px;padding:8px 16px;border:1px solid var(--line);
background:#fff;color:var(--ink);border-radius:7px;cursor:pointer;transition:.15s}
button:hover{border-color:var(--brand);color:var(--brand)}
button.primary{background:var(--brand);color:#fff;border-color:var(--brand)}
button.primary:hover{background:#1d4ed8;color:#fff}
input,select{font:inherit;font-size:14px;padding:8px 11px;border:1px solid var(--line);
border-radius:7px;background:#fff;color:var(--ink)}
input:focus,select:focus{outline:none;border-color:var(--brand)}
#file{flex:1;min-width:320px;font-family:"Cascadia Mono",Consolas,"Courier New",monospace;font-size:13px}
.status{font-size:13px;color:var(--muted);margin-left:auto}
.status.err{color:var(--fail)}
.hint{font-size:13px;color:var(--muted);margin:-2px 0 12px}
#info,#gstats{font-family:"Cascadia Mono",Consolas,"Courier New",monospace;font-size:13px;
background:#f8fafc;border:1px solid var(--line);border-radius:7px;padding:8px 12px;
white-space:pre-wrap;margin-top:10px;color:var(--ink)}
#wrap{max-height:600px;overflow:auto;border:1px solid var(--line);border-radius:8px;margin-top:12px}
table{border-collapse:collapse;font-size:13px;width:100%}
th,td{border-bottom:1px solid var(--line);border-right:1px solid var(--line);
padding:6px 11px;text-align:right;white-space:nowrap}
th{background:#f1f5f9;position:sticky;top:0;z-index:2;font-weight:600;color:var(--muted)}
td:first-child,th:first-child{text-align:center;color:var(--muted);position:sticky;left:0;
background:#fff;z-index:1;min-width:56px;font-family:"Cascadia Mono",Consolas,monospace}
th:first-child{background:#f1f5f9;z-index:3}
tbody tr:hover td{background:#f8fafc}
tbody tr.pass td{background:#f0fdf4}
tbody tr:hover td{background:#f1f5f9}
#nav{display:flex;align-items:center;gap:8px;margin-top:12px}
#page{font-family:"Cascadia Mono",Consolas,monospace;font-size:13px;color:var(--muted)}
#start{width:90px}
canvas{border:1px solid var(--line);border-radius:8px;background:#fff;
display:block;margin-top:12px;max-width:100%}
.badge{font-size:12px;padding:2px 8px;border-radius:20px;background:var(--brand-soft);
color:var(--brand)}
header{display:flex;justify-content:space-between;align-items:flex-start}
#lang{font-size:13px;padding:5px 12px}
footer{margin-top:24px;padding-top:14px;border-top:1px solid var(--line);
text-align:center;color:var(--muted);font-size:12px}
footer a{color:var(--brand);text-decoration:none}
footer a:hover{text-decoration:underline}
</style></head><body>
<div class="wrap">
<header>
<div>
<h1 data-i18n="title">NPZ 查看器<span class="dot">.</span></h1>
<div class="sub" data-i18n="subtitle">打开任意 NumPy 归档，浏览数组、按条件分组、绘制任意两列散点</div>
</div>
<button id="lang" title="Switch language">EN</button>
</header>

<div class="card">
<h2><span class="n">1</span><span data-i18n="openFile">打开文件</span></h2>
<div class="row">
<button id="pick" class="primary" data-i18n="pickFile">选择 npz 文件</button>
<input id="file" data-i18n-ph="filePh" placeholder="或用系统对话框选择，也可直接粘贴路径">
<button id="open" data-i18n="open">打开</button>
<span id="status" class="status"></span>
</div>
</div>

<div class="card" id="groupbox" style="display:none">
<h2><span class="n">2</span><span data-i18n="groupBy">按列分组</span></h2>
<div class="hint" data-i18n="groupHint">选择一列及其取值，查看该组数据</div>
<div class="row">
<label data-i18n="groupCol">分组列</label><select id="gp"></select>
<label data-i18n="valueCol">取值</label><select id="gv"></select>
<button id="gload" class="primary" data-i18n="viewCell">查看该格</button>
<button id="gcsv" data-i18n="exportCsv">导出 CSV</button>
<span id="gstatus" class="status"></span>
</div>
<div id="gstats"></div>
<canvas id="gscatter" width="760" height="320"></canvas>
</div>

<div class="card" id="scatterbox" style="display:none">
<h2><span class="n">3</span><span data-i18n="scatter">任意两列散点</span></h2>
<div class="row">
<label>X</label><select id="sx"></select>
<label>Y</label><select id="sy"></select>
<button id="sdraw" class="primary" data-i18n="draw">画散点</button>
<span id="sstatus" class="status"></span>
</div>
<canvas id="scatter" width="760" height="360"></canvas>
</div>

<div class="card">
<h2><span class="n">4</span><span data-i18n="dataTable">数据表</span></h2>
<div id="info"></div>
<div id="nav">
<button id="prev" data-i18n="prev">上一页</button>
<span id="page"></span>
<button id="next" data-i18n="next">下一页</button>
<label data-i18n="gotoRow">跳到行</label><input id="start" size="8" placeholder="0">
</div>
<div id="wrap"><table id="tbl"></table></div>
</div>
</div>
<footer>Contact: <a href="mailto:wbstructures@qq.com">wbstructures@qq.com</a></footer>
<script>
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const I18N={
 zh:{title:'NPZ 查看器.',subtitle:'打开任意 NumPy 归档，浏览数组、按列分组、绘制任意两列散点',
 openFile:'打开文件',pickFile:'选择 npz 文件',filePh:'或用系统对话框选择，也可直接粘贴路径',open:'打开',
 groupBy:'按列分组',groupHint:'选择一列及其取值，查看该组数据',groupCol:'分组列',valueCol:'取值',
 viewCell:'查看该格',exportCsv:'导出 CSV',
 scatter:'任意两列散点',draw:'画散点',dataTable:'数据表',prev:'上一页',next:'下一页',gotoRow:'跳到行',
 arrays:'个数组',rows:'行',pass:'全部通过'},
 en:{title:'NPZ Viewer.',subtitle:'Open any NumPy archive, browse arrays, group by columns, plot any two columns',
 openFile:'Open file',pickFile:'Choose npz file',filePh:'or pick a file with the dialog, or paste a path',open:'Open',
 groupBy:'Group by column',groupHint:'Choose a column and one of its values',groupCol:'Column',valueCol:'Value',
 viewCell:'View cell',exportCsv:'Export CSV',
 scatter:'Scatter of any two columns',draw:'Plot',dataTable:'Data table',prev:'Previous',next:'Next',gotoRow:'Go to row',
 arrays:'arrays',rows:'rows',pass:'all pass'}};
let LANG='zh';
function applyLang(){
 const d=I18N[LANG];
 document.querySelectorAll('[data-i18n]').forEach(e=>{
   const key=e.dataset.i18n;if(d[key]!==undefined)e.textContent=d[key];
 });
 document.querySelectorAll('[data-i18n-ph]').forEach(e=>{
   const key=e.dataset.i18nPh;if(d[key]!==undefined)e.placeholder=d[key];
 });
 $('lang').textContent=(LANG==='zh'?'EN':'中文');
 document.documentElement.lang=LANG;
}
$('lang').onclick=()=>{LANG=(LANG==='zh'?'en':'zh');
 try{localStorage.setItem('npz_lang',LANG)}catch(e){} applyLang();renumber();};
try{const sl=localStorage.getItem('npz_lang');if(sl==='en')LANG='en'}catch(e){}
applyLang();
let PATH='',KEY='',START=0;
(async()=>{
 const r=await (await fetch('/api/default')).json();
 if(r.path){$('file').value=r.path;try{$('open').click()}catch(e){}}
 renumber();
})();
try{renumber()}catch(e){}
$('pick').onclick=async()=>{
 const r=await (await fetch('/api/pickfile')).json();
 if(r.path){$('file').value=r.path;$('open').click();}
 else if(r.error){$('status').textContent=r.error;$('status').className='status err';}
};
$('open').onclick=async()=>{
 PATH=$('file').value.trim();
 const r=await (await fetch('/api/keys?path='+encodeURIComponent(PATH))).json();
 if(r.error){$('status').textContent=r.error;return}
 $('status').className='status';
 $('status').textContent=PATH+'  ->  '+r.keys.length+' 个数组';
 const avail=r.keys.filter(k=>k.shape==='('+r.tableLen+',)');
 if(avail.length>=1){
   $('groupbox').style.display='block';
   const sp=$('gp');sp.innerHTML='';
   avail.forEach(k=>{const o=document.createElement('option');o.value=k.name;o.textContent=k.name;sp.appendChild(o)});
   sp.onchange=loadValues;sp.value=avail[0].name;loadValues();
 } else $('groupbox').style.display='none';
 $('info').textContent='';$('tbl').innerHTML='';
 $('gstatus').textContent='';$('gstats').textContent='';
 const gc=$('gscatter');if(gc){gc.getContext('2d').clearRect(0,0,gc.width,gc.height)}
 window.ALLMODE=false;START=0;
 const sp=$('sx'),sq=$('sy');sp.innerHTML='';sq.innerHTML='';
 r.keys.forEach(k=>{
  if(!k.numeric) return;
  if(k.shape!=='('+r.tableLen+',)' && k.shape!=='(0,)') return;
  const o=document.createElement('option');o.value=k.name;o.textContent=k.name;sp.appendChild(o);
  const o2=document.createElement('option');o2.value=k.name;o2.textContent=k.name;sq.appendChild(o2);
 });
 if(sp.options.length>=2){$('scatterbox').style.display='block';
 } else $('scatterbox').style.display='none';
 renumber();
 loadTable();
};
function renumber(){
 let i=1;
 document.querySelectorAll('.card').forEach(c=>{
   if(getComputedStyle(c).display==='none')return;
   const n=c.querySelector('.n');if(n)n.textContent=i++;
 });
}
async function loadTable(forceAll){
 const all=(forceAll||window.ALLMODE)?'&all=1':'';
 const u='/api/table?path='+encodeURIComponent(PATH)+'&start='+START+all;
 const r=await (await fetch(u)).json();
 if(r.error){$('info').textContent=r.error;return}
 $('info').textContent='完整表 '+r.cols.length+' 列  '+r.stat;
 $('page').textContent=' 行 '+r.start+' - '+(r.start+r.rows.length-1)+' / '+r.total+'  ';
 $('start').value=r.start;
 if(!r.rows.length){$('tbl').innerHTML='<tr><td>（空表，0 行）</td></tr>';return}
 const head='<tr><th>idx</th>'+r.cols.map(c=>'<th>'+esc(c)+'</th>').join('')+'</tr>';
 const flags=r.flags||[];
 const body=r.rows.map((row,i)=>{
   const pass=flags[i]?' class="pass"':'';
   return '<tr'+pass+'><td>'+(r.start+i)+'</td>'+row.map(v=>'<td>'+esc(v)+'</td>').join('')+'</tr>';
 }).join('');
 $('tbl').innerHTML=head+body;
 if(!window.ALLMODE && r.total<=5000 && START===0){window.ALLMODE=true;loadTable(true);return}
}
async function load(){
 const u='/api/data?path='+encodeURIComponent(PATH)+'&key='+encodeURIComponent(KEY)+'&start='+START+(window.ALLMODE?'&all=1':'');
 const r=await (await fetch(u)).json();
 if(r.error){$('info').textContent=r.error;return}
 $('info').textContent='数组 '+KEY+'  shape='+r.shape+' dtype='+r.dtype+'  '+r.stat;
 $('page').textContent=' 行 '+r.start+' - '+(r.start+r.rows.length-1)+' / '+r.total+'  ';
 $('start').value=r.start;
 const head='<tr><th>idx</th>'+r.cols.map(c=>'<th>'+esc(c)+'</th>').join('')+'</tr>';
 const body=r.rows.map((row,i)=>'<tr><td>'+(r.start+i)+'</td>'+row.map(v=>'<td>'+esc(v)+'</td>').join('')+'</tr>').join('');
 $('tbl').innerHTML=head+body;
}
$('prev').onclick=()=>{START=Math.max(0,START-100);loadTable()};
$('next').onclick=()=>{START=START+100;loadTable()};
$('start').onchange=()=>{START=Math.max(0,parseInt($('start').value)||0);loadTable()};
async function loadValues(){
 const u='/api/goptions?path='+encodeURIComponent(PATH)+'&column='+encodeURIComponent($('gp').value);
 const r=await (await fetch(u)).json();
 const sv=$('gv');sv.innerHTML='';
 (r.values||[]).forEach(v=>{const o=document.createElement('option');o.value=v;o.textContent=v;sv.appendChild(o)});
 $('gstatus').textContent='';$('gstats').textContent='';
}
$('gload').onclick=async()=>{
 const u='/api/cell?path='+encodeURIComponent(PATH)+'&c='+encodeURIComponent($('gp').value)+'&v='+encodeURIComponent($('gv').value);
 const r=await (await fetch(u)).json();
 if(r.error){$('gstatus').textContent=r.error;return}
 window.ALLMODE=false;
 $('gstatus').textContent=$('gp').value+'='+$('gv').value+' -> '+r.n+' 行';
 $('gstats').textContent=r.summary;
 showRows(r.keys,r.rows,0);
 drawScatter(r.keys,r.rows,r.flags);
};
function drawScatter(keys,rows,flags){
 const xn=$('sx').value,yn=$('sy').value;
 if(!keys.includes(xn)||!keys.includes(yn))return;
 const c=$('gscatter'),x=c.getContext('2d');x.clearRect(0,0,c.width,c.height);
 const ix=keys.indexOf(xn),iy=keys.indexOf(yn);
 const mk=flags||[];
 const pts=rows.map((row,i)=>({x:+row[ix],y:+row[iy],ok:!!mk[i]})).filter(p=>Number.isFinite(p.x)&&Number.isFinite(p.y));
 if(!pts.length)return;
 const xs=pts.map(p=>p.x),ys=pts.map(p=>p.y);
 const x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);
 const px=v=>34+(v-x0)/((x1-x0)||1)*(c.width-52);
 const py=v=>c.height-28-(v-y0)/((y1-y0)||1)*(c.height-48);
 pts.forEach(p=>{x.fillStyle=p.ok?'rgba(46,125,50,.28)':'rgba(200,70,55,.18)';
   x.fillRect(px(p.x)-1,py(p.y)-1,2,2)});
 x.fillStyle='#333';x.font='12px sans-serif';
 x.fillText(xn,c.width-42,c.height-8);x.fillText(yn,4,14);
 x.fillText(xn+' ['+x0.toFixed(3)+','+x1.toFixed(3)+']',34,c.height-8);
 x.fillText(yn+' ['+y0.toFixed(3)+','+y1.toFixed(3)+']',4,30);
}
$('gcsv').onclick=async()=>{
 const u='/api/cellcsv?path='+encodeURIComponent(PATH)+'&c='+encodeURIComponent($('gp').value)+'&v='+encodeURIComponent($('gv').value);
 const t=await (await fetch(u)).text();
 const b=new Blob([t],{type:'text/csv;charset=utf-8'}),a=document.createElement('a');
 a.href=URL.createObjectURL(b);a.download='group_'+$('gp').value+'.csv';a.click();
 URL.revokeObjectURL(a.href);
};
function showRows(keys,rows,start){
 const head='<tr><th>idx</th>'+keys.map(c=>'<th>'+esc(c)+'</th>').join('')+'</tr>';
 const body=rows.map((row,i)=>'<tr><td>'+(start+i)+'</td>'+row.map(v=>'<td>'+esc(v)+'</td>').join('')+'</tr>').join('');
 $('tbl').innerHTML=head+body;
 $('info').textContent='分组视图 '+keys.length+' 列';
}
$('sdraw').onclick=async()=>{
 const x=$('sx').value,y=$('sy').value;
 if(!x||!y){$('sstatus').textContent='需要两列';return}
 $('sstatus').textContent='取数中...';
 const u='/api/scatter?path='+encodeURIComponent(PATH)+'&x='+encodeURIComponent(x)+'&y='+encodeURIComponent(y);
 const r=await (await fetch(u)).json();
 if(r.error){$('sstatus').textContent=r.error;return}
 $('sstatus').textContent=r.n+' 点（采样自 '+r.total+' 行）';
 drawAny(x,y,r.x,r.y,r.ok);
};
function drawAny(xn,yn,xs,ys,ok){
 const c=$('scatter'),g=c.getContext('2d');g.clearRect(0,0,c.width,c.height);
 if(!xs.length)return;
 const x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);
 const px=v=>52+(v-x0)/((x1-x0)||1)*(c.width-72);
 const py=v=>c.height-38-(v-y0)/((y1-y0)||1)*(c.height-62);
 xs.forEach((v,i)=>{
   g.fillStyle=(ok&&ok[i])?'rgba(46,125,50,.55)':'rgba(60,110,190,.45)';
   g.fillRect(px(v)-1.5,py(ys[i])-1.5,3,3);
 });
 g.fillStyle='#333';g.font='12px sans-serif';
 g.fillText(xn+' ['+x0.toPrecision(4)+','+x1.toPrecision(4)+']',52,c.height-8);
 g.fillText(yn+' ['+y0.toPrecision(4)+','+y1.toPrecision(4)+']',4,14);
}
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    server_version = "NPZViewer/1.0"
    sys_version = ""

    def log_message(self, *a):
        pass

    def send(self, body, ctype="application/json; charset=utf-8"):
        b = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; script-src 'self' 'unsafe-inline'; "
                         "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
                         "connect-src 'self'; object-src 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(b)

    def host_ok(self):
        """挡住 DNS rebinding：只接受本机地址访问。"""
        host = (self.headers.get("Host") or "").lower()
        good = {"%s:%d" % (HOST, PORT), "localhost:%d" % PORT, HOST, "localhost"}
        return not host or host in good

    def do_GET(self):
        if not self.host_ok():
            self.send_response(403)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write("Forbidden".encode("utf-8"))
            return
        u = urlparse(self.path)
        q = parse_qs(u.query, encoding="utf-8", errors="replace")
        raw_path = resolve_path(q["path"][0]) if "path" in q else ""
        if raw_path:
            note_path(raw_path)
        try:
            if u.path in ("/", ""):
                self.send(HTML, "text/html; charset=utf-8")
            elif u.path == "/api/default":
                self.send(jd({"path": SAMPLE_REL if os.path.isfile(SAMPLE) else ""}))
            elif u.path == "/api/pickfile":
                if not _PICK_BUSY.acquire(blocking=False):
                    self.send(jd({"error": "文件对话框已打开"}))
                    return
                try:
                    while not _PICK_RES.empty():
                        _PICK_RES.get_nowait()
                    _PICK_Q.put(1)
                    try:
                        res = _PICK_RES.get(timeout=180)
                    except queue.Empty:
                        res = {"error": "文件对话框超时，请直接粘贴路径"}
                    self.send(jd(res))
                finally:
                    _PICK_BUSY.release()
            elif u.path == "/api/goptions":
                with np.load(raw_path, allow_pickle=False) as z:
                    col = q.get("column", [""])[0]
                    if col not in z.files:
                        self.send(jd({"error": "列不存在"}))
                        return
                    vals = [fmt(x) for x in np.unique(z[col])]
                self.send(jd({"values": vals}))
            elif u.path in ("/api/cell", "/api/cellcsv"):
                with np.load(raw_path, allow_pickle=False) as z:
                    col = q.get("c", [""])[0]
                    if col not in z.files:
                        self.send(jd({"error": "列不存在"}))
                        return
                    idx = np.flatnonzero(match_value(z[col], q.get("v", [""])[0]))
                    keys = [k for k in z.files
                            if z[k].ndim == 1 and len(z[k]) == len(z[col])]
                    cols = {k: z[k][idx] for k in keys}
                    if u.path == "/api/cellcsv":
                        lines = [csv_line(keys)]
                        lines += [csv_line([fmt(cols[k][j]) for k in keys])
                                  for j in range(len(idx))]
                        self.send("\ufeff" + "\n".join(lines), "text/csv; charset=utf-8")
                        return
                    rows = [[fmt(cols[k][j]) for k in keys] for j in range(len(idx))]
                    bool_keys = [k for k in keys
                                 if z[k].dtype.kind == "b" and len(z[k]) == len(z[col])]
                    summary = "行数 %d" % len(idx)
                    flags = None
                    if bool_keys:
                        flags = np.ones(len(idx), dtype=bool)
                        for k in bool_keys:
                            flags &= cols[k].astype(bool)
                        summary += "  布尔列全通过 %d" % int(flags.sum())
                self.send(jd({"n": len(idx), "keys": keys, "rows": rows,
                              "summary": summary,
                              "flags": [int(x) for x in flags] if flags is not None else []}))
            elif u.path == "/api/scatter":
                with np.load(raw_path, allow_pickle=False) as z:
                    xk, yk = q["x"][0], q["y"][0]
                    if xk not in z.files or yk not in z.files:
                        self.send(jd({"error": "列不存在"}))
                        return
                    xv, yv = z[xk], z[yk]
                    if not (np.issubdtype(xv.dtype, np.number)
                            and np.issubdtype(yv.dtype, np.number)):
                        self.send(jd({"error": "只能对数值列画散点"}))
                        return
                    if np.iscomplexobj(xv) or np.iscomplexobj(yv):
                        self.send(jd({"error": "复数列不支持画散点"}))
                        return
                    total = min(len(xv), len(yv))
                    idx = (np.linspace(0, total - 1, min(MAX_PLOT_POINTS, total), dtype=int)
                           if total else np.array([], dtype=int))
                    bool_cols = [z[k] for k in z.files
                                 if z[k].dtype.kind == "b" and len(z[k]) >= total]
                    pts, ok = [], [] if bool_cols else None
                    for i in idx:
                        x, y = finite(xv[i]), finite(yv[i])
                        if x is None or y is None:
                            continue
                        pts.append((x, y))
                        if bool_cols:
                            ok.append(all(bool(a[i]) for a in bool_cols))
                self.send(jd({"x": [p[0] for p in pts], "y": [p[1] for p in pts],
                              "ok": ok, "n": len(pts), "total": total}))
            elif u.path == "/api/keys":
                with np.load(raw_path, allow_pickle=False) as z:
                    keys, lens = [], []
                    for k in z.files:
                        a = z[k]
                        keys.append({"name": k, "shape": str(a.shape),
                                     "dtype": str(a.dtype),
                                     "numeric": bool(np.issubdtype(a.dtype, np.number))})
                        if a.ndim == 1 and a.size:
                            lens.append(a.size)
                    table_len = Counter(lens).most_common(1)[0][0] if lens else 0
                self.send(jd({"keys": keys, "tableLen": table_len}))
            elif u.path == "/api/table":
                start = max(0, int(q.get("start", ["0"])[0]))
                want_all = q.get("all", ["0"])[0] == "1"
                with np.load(raw_path, allow_pickle=False) as z:
                    one_d = {k: z[k] for k in z.files if z[k].ndim == 1}
                    lens = [len(a) for a in one_d.values() if len(a) > 0]
                    length = Counter(lens).most_common(1)[0][0] if lens else 0
                    cols = [k for k, a in one_d.items() if len(a) == length]
                    n = length if want_all else min(PAGE, max(0, length - start))
                    data = {k: one_d[k][start:start + n] for k in cols}
                    stat = ""
                    flags = None
                    bool_cols = [one_d[k] for k in cols if one_d[k].dtype.kind == "b"]
                    if bool_cols:
                        flags = np.ones(n, dtype=bool)
                        for a in bool_cols:
                            flags &= a[start:start + n].astype(bool)
                        stat = "布尔列全通过 %d" % int(flags.sum())
                rows = [[fmt(data[k][j]) for k in cols] for j in range(n)]
                self.send(jd({"cols": cols, "rows": rows, "total": length,
                              "start": start, "stat": stat,
                              "flags": [int(x) for x in flags] if flags is not None else []}))
            elif u.path == "/api/data":
                key = q["key"][0]
                start = max(0, int(q.get("start", ["0"])[0]))
                want_all = q.get("all", ["0"])[0] == "1"
                with np.load(raw_path, allow_pickle=False) as z:
                    a = z[key]
                    shape, dtype = a.shape, str(a.dtype)
                    rows_axis = a.reshape(a.shape[0], -1) if a.ndim > 1 else a.reshape(-1, 1)
                    total = rows_axis.shape[0]
                    n = total if want_all else min(PAGE, max(0, total - start))
                    sl = rows_axis[start:start + n]
                    stat = ""
                    if np.issubdtype(a.dtype, np.number) and a.size:
                        vals = np.real(a) if np.iscomplexobj(a) else a
                        vals = vals[np.isfinite(vals)]
                        if vals.size:
                            stat = "min=%.6g max=%.6g mean=%.6g" % (
                                float(np.min(vals)), float(np.max(vals)), float(np.mean(vals)))
                    if a.ndim <= 1:
                        cols = ["值"]
                        rows = [[fmt(v[0])] for v in sl]
                    else:
                        cols = ["c%d" % i for i in range(min(rows_axis.shape[1], 40))]
                        rows = [[fmt(v) for v in row[:len(cols)]] for row in sl]
                self.send(jd({"shape": shape, "dtype": dtype, "stat": stat,
                              "start": start, "total": total,
                              "cols": cols, "rows": rows}))
            else:
                self.send_response(404)
                self.end_headers()
        except Exception as ex:
            self.send(jd({"error": "%s: %s" % (type(ex).__name__, ex)}))


def main():
    global PORT
    ap = argparse.ArgumentParser(description="通用 NPZ 查看器，仅监听本机")
    ap.add_argument("--port", type=int, default=8771, help="监听端口，默认 8771")
    args = ap.parse_args()
    if not 1 <= args.port <= 65535:
        ap.error("端口须在 1 到 65535 之间")
    PORT = args.port
    try:
        srv = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError as ex:
        print("启动失败：无法监听 %s:%d（%s）" % (HOST, PORT, ex), file=sys.stderr)
        return 1
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print("NPZ 查看器: http://%s:%d" % (HOST, PORT))
    print("Ctrl+C 停止")
    try:
        while True:
            try:
                _PICK_Q.get(timeout=0.25)
            except queue.Empty:
                continue
            pick_in_main_thread()
    except KeyboardInterrupt:
        pass
    finally:
        srv.shutdown()
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
