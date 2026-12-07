# NPZ Viewer

A local viewer for NumPy `.npz` archives. Open any npz file, browse arrays, inspect the full table, and plot any two numeric columns. The server listens on localhost only, uploads nothing, and never writes to the files you view.

[English](#english) | [中文](#chinese)

---

<a id="english"></a>

## English

### Features

- Open any `.npz` file regardless of its name. List every array with name, shape, dtype, and a numeric flag.
- The data table aligns all equal-length one-dimensional fields. Paging and row jump are available, and small files expand to all rows automatically.
- Scatter-plot any two numeric columns, whatever their names, units, or magnitudes. Up to 5000 points are sampled evenly across the row index, so a 5000-row file is drawn at roughly one point per row while a million-row file still renders quickly. Boolean columns, when present, are combined and used to color passing rows.
- A grouping panel is available when the archive has equal-length one-dimensional columns. Pick any column and one of its values to filter the rows, with CSV export.
- Switch between Chinese and English. The language preference is stored in the browser.
- A synthetic sample dataset loads on startup, shown as the relative path `sample/sample_data.npz`. Relative paths are resolved against the viewer directory, so the page contains no machine-specific absolute paths.

### Run

**Windows.** Double-click `启动查看器.bat`. It starts the local service and opens the page in the default browser. The log goes to `%TEMP%\npz_viewer.log`. Run `stop_viewer.bat` to stop the service.

**Command line.** Requires Python 3.8 or newer and numpy. The file dialog uses the standard-library `tkinter`, included with official Windows and macOS installers, and possibly separate on Linux. Without tkinter you can still paste a path directly. Both relative and absolute paths are accepted.

From this directory

```
python npz_viewer.py --port 8771
```

Or from any directory using a full path

```
python "path/to/npz-viewer/npz_viewer.py" --port 8771
```

The script locates its sample data relative to itself, so the folder can be renamed or moved anywhere. Open `http://127.0.0.1:8771`. Press Ctrl+C to stop.

### Interface cards

Cards are numbered by visibility. Hidden cards take no number.

1. Open file. Pick a path with the system dialog or paste one into the input.
2. Group by column. Choose a column and one of its values to filter rows.
3. Scatter of any two columns. Shown only when at least two equal-length numeric columns exist.
4. Data table. All equal-length one-dimensional fields side by side, with paging.

### Scatter of any two columns

This replaces the throwaway plotting script. Every numeric column of equal length appears in both the X and Y dropdowns, so any pair can be drawn without touching code. Column names carry no meaning to the viewer, and neither do units or magnitudes. A pair whose axes differ by six orders of magnitude is plotted as readily as a matched pair, because the axes rescale to the data.

![Scatter of columns A and F from the sample archive](docs/scatter-any-two-columns.png)

The figure above is column A against column F from the bundled sample. A spans `[0, 1]` while F spans `-1.17e5` to `2.005e6`, so the two axes differ by six orders of magnitude, and the plot still shows the trend rather than collapsing into a line. Nothing was configured to make this work: the two columns were selected from the dropdowns and the button pressed.

Points are sampled evenly across the row index rather than truncated to the first N rows, so the shape of the whole dataset survives at any length. A 5000-row file is drawn at roughly one point per row, and a million-row file still renders quickly at the same 5000-point budget.

Rows whose coordinates contain `NaN` or infinity are dropped before plotting instead of breaking the response. When the archive also has boolean columns, their combination travels alongside the points, so passing and failing rows can be told apart by color. The scatter panel appears only when at least two equal-length numeric columns exist. Complex-valued columns are rejected with a message rather than silently discarding the imaginary part.

### Sample data

`sample/sample_data.npz` is synthetic display data: 5000 rows and 10 columns (A to J) spanning 1e-3 to 1e6, including linear, quadratic, periodic, exponential, and discrete patterns. All values are randomly generated. Regenerate it by running `python make_sample.py` inside `sample`.

### Files

| File | Purpose |
|---|---|
| `npz_viewer.py` | Server and page, the only program file |
| `启动查看器.bat` | Windows launcher, picks Python and opens the browser |
| `stop_viewer.bat` | Stops the service by port |
| `sample/sample_data.npz` | Sample dataset, loaded by default |
| `sample/make_sample.py` | Sample data generator |
| `docs/scatter-any-two-columns.png` | Screenshot of the scatter panel |
| `requirements.txt` | Runtime dependency |
| `.gitignore` | Ignores caches and logs |
| `README.md` | This document |
| `LICENSE` | MIT license |

The directory containing `npz_viewer.py` can be distributed as a standalone project.

### Privacy and security

- All reading and computation happen locally. The service binds to `127.0.0.1`, never listens on external addresses, and makes no outbound requests.
- Only requests with a localhost Host header are accepted, which resists DNS rebinding. A strict CSP blocks external scripts, styles, and network calls.
- Archives are loaded with `allow_pickle=False`, so no pickle code executes. Table content is HTML-escaped before rendering, and CSV export quotes fields and blocks formula injection.
- Viewed files are never written. Opened paths are kept only for the current session to seed the file dialog, and are not persisted across sessions.

### License

MIT. See `LICENSE`.

---

<a id="chinese"></a>

## 中文

### 功能

- 打开任意 `.npz` 文件，与文件名无关。列出全部数组的名称、形状、数据类型和是否为数值列。
- 数据表把所有等长的一维字段并排显示，默认每页 100 行，可翻页、跳行。小文件自动展开全部行。
- 散点图可选任意两个数值列，等距采样最多 5000 点。若文件含布尔列，自动合并后用于标记通过的行。
- 归档含等长一维列时显示分组区。任选一列及其取值筛选行，给出行数和布尔列通过数，可导出 CSV。
- 中英文界面切换，语言偏好保存在本机浏览器。
- 启动即加载脱敏示例数据集，界面显示相对路径 `sample/sample_data.npz`。相对路径按查看器目录解析，页面里不含机器相关的绝对路径。

### 运行

**Windows。** 双击 `启动查看器.bat`。脚本在本机启动服务并用默认浏览器打开页面，日志写到 `%TEMP%\npz_viewer.log`。停止服务双击 `stop_viewer.bat`。

**命令行。** 需要 Python 3.8 以上和 numpy。文件选择对话框使用标准库 tkinter，Windows 与 macOS 的官方安装包通常自带，Linux 可能要单独安装。未安装 tkinter 时仍可通过粘贴路径打开文件。相对路径和绝对路径都支持。

在查看器目录内执行

```
python npz_viewer.py --port 8771
```

也可以从任意目录用完整路径启动

```
python "path/to/npz-viewer/npz_viewer.py" --port 8771
```

脚本按自身所在目录定位示例数据，因此整个文件夹改名或搬到任意路径都能用。浏览器打开 `http://127.0.0.1:8771`。按 Ctrl+C 停止服务。

### 界面卡片

页面按可见卡片自动编号。隐藏的卡片不占号。

1. 打开文件。用系统对话框选择路径，或直接粘贴路径后点打开。
2. 按列分组。任选一列及其取值筛选行。
3. 任意两列散点。仅当至少有两个等长数值列时显示。
4. 数据表。所有等长一维字段并排，支持翻页。

### 任意两列散点

这一块替代的就是平时随手写的那个画图脚本。所有等长的数值列都会同时出现在 X 和 Y 的下拉框里，任意组合都能直接画，不用改代码。列名对查看器没有含义，单位和量级也不影响。两轴相差六个数量级也能照常画，坐标会按数据自动缩放。

![示例数据中 A 与 F 两列的散点](docs/scatter-any-two-columns.png)

上图是示例数据里 A 列对 F 列。A 的范围是 `[0, 1]`，F 从 `-1.17e5` 跨到 `2.005e6`，两轴相差六个数量级，画出来趋势依然清楚，没有塌成一条线。这张图没有任何额外配置：在下拉框里选中两列，点一下按钮，就是这样。

取点是按行号等距采样，而不是只截前 N 行，所以数据整体的形状在任何长度下都能保留。5000 行的文件基本一行一点，百万行的文件同样在 5000 点的预算内快速出图。

坐标含 `NaN` 或无穷大的行会先剔掉再画，不会让响应解析失败。文件里若有布尔列，它们的组合会随点一起传过去，通过和未通过的行可以用颜色区分。散点区只在至少有两个等长数值列时出现。复数列会直接给出提示，不会悄悄丢掉虚部。

### 示例数据

`sample/sample_data.npz` 是随机生成的展示数据，5000 行、10 列（A 到 J），量级从 1e-3 到 1e6，包含线性、二次、周期、指数和离散形态。全部为随机生成。在 `sample` 目录内执行 `python make_sample.py` 可重新生成。

### 文件清单

| 文件 | 用途 |
|---|---|
| `npz_viewer.py` | 服务与页面，唯一的程序文件 |
| `启动查看器.bat` | Windows 启动器，自动选择 Python 并打开浏览器 |
| `stop_viewer.bat` | 按端口停止服务 |
| `sample/sample_data.npz` | 示例数据集，默认打开 |
| `sample/make_sample.py` | 示例数据生成脚本 |
| `docs/scatter-any-two-columns.png` | 散点面板的截图 |
| `requirements.txt` | 运行依赖 |
| `.gitignore` | 忽略缓存与日志 |
| `README.md` | 本说明 |
| `LICENSE` | MIT 许可 |

`npz_viewer.py` 所在目录可以整体作为独立项目分发。

### 隐私与安全

- 所有读取和计算都在本机完成。服务绑定 `127.0.0.1`，不监听外部地址，不向外部域名请求。
- 只接受本机 Host 的 HTTP 请求，抵御 DNS rebinding。页面设置严格 CSP，阻断外部脚本、样式与网络请求。
- 用 `allow_pickle=False` 加载 npz，不执行归档中的 pickle。表格内容在写入页面前统一转义，导出 CSV 时正确引号并阻断公式注入。
- 不写入被查看的文件。打开过的文件路径只在本次会话内用于文件对话框的默认目录，不跨会话保存。

### 许可

MIT，见 `LICENSE`。
