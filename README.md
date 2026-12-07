# NPZ Viewer

A local viewer for NumPy `.npz` archives. Open any npz file, browse arrays, inspect the full table, and plot any two numeric columns. The server listens on localhost only, uploads nothing, and never writes to the files you view.

[English](#english) | [中文](#chinese)

---

<a id="english"></a>

## English

### Features

- Open any `.npz` file regardless of its name. List every array with name, shape, dtype, and a numeric flag.
- The data table aligns all equal-length one-dimensional fields. Paging and row jump are available, and small files expand to all rows automatically.
- Scatter-plot any two numeric columns, with up to 5000 evenly sampled points. Boolean columns, when present, are combined and used to color passing rows.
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
