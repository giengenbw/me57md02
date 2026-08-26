# me57md02：SAP Material 安全桌面自动化

## 1. 项目功能介绍

本项目在 Windows 10/11 德语界面的三屏环境中，读取“Bestellung anlegen”表格的 Position 与 Material，把 Material 送到“Einzelplanung -mehrstufig-”，按配置的三次 Enter，并点击返回箭头。默认是 **Dry-run**，正式运行前必须校准、验证并人工修改配置。

它不会登录、绕过权限或验证码，不会保存采购订单，不会修改数量、价格、交期、工厂，也不会自动确认未知弹窗。通用桌面自动化无法保证识别所有 SAP 主题、Business Client、浏览器或企业弹窗，因此异常即停，且必须人工监督。

> 请先在测试环境或无业务影响的场景中验证。本程序通过模拟鼠标和键盘操作 SAP，错误的坐标、窗口状态或页面延迟可能导致误操作。运行期间请保持人工监督。

## 2. 自动化流程

1. 激活源页面，验证 Position 10。
2. 点击 Material 单元格，用 Ctrl+C 从剪贴板读取，保留前导零并验证格式。
3. 激活目标页面或已校准标签。
4. 找到 Material 输入框，Ctrl+A、Backspace、Ctrl+V。
5. 按第一次 Enter，等待画面稳定；按第二次 Enter并等待；按第三次 Enter并等待。
6. 优先模板识别返回箭头，失败时使用窗口相对校准坐标。
7. 验证返回初始页面。
8. 返回源页面并处理 Position 20、30……直至配置上限或异常。
9. 写入日志、错误截图和 CSV 结果。

## 3. 为什么不能使用固定绝对坐标

Windows 将所有屏幕组成一个“虚拟桌面”。主屏左侧或上方的屏幕会出现负 X/Y；主屏也不一定在最左侧。不同分辨率、窗口移动、窗口未最大化、排列改变和 100%/125%/150% 缩放都会改变桌面坐标。因此本项目保存 `窗口左上角 + 相对坐标`，每次重新找窗口，并在点击前检查坐标仍在目标窗口内。跨屏窗口虽能识别，但建议自动化时让窗口完整放在一块屏幕上。

## 4. 使用前准备

- 打开源页面和目标页面，确认均处于初始、安全状态。
- 三块屏幕应连接并选择德语 Windows 的“Diese Anzeigen erweitern”。
- 关闭遮挡 SAP 的窗口；避免 Teams、Outlook 和系统通知覆盖控件。
- 不要在运行中手动使用鼠标或键盘。
- 不要以管理员身份运行 SAP 而以普通权限运行脚本。Windows 会阻止低权限程序控制高权限窗口。优先让二者都以普通权限运行。

## 5. 从零安装 Python 3.11

1. 浏览器打开 `https://www.python.org/downloads/windows/`。
2. 找到 Python 3.11 的 Windows 版本，下载 **Windows installer (64-bit)**。
3. 双击安装器，务必勾选 **Add Python to PATH**，再点 **Install Now**。
4. 按 `Win + R`，输入 `cmd`，回车。
5. 输入 `python --version`，应出现 Python 3.11.x；再输入 `pip --version`。
6. 若 `python` 打开 Microsoft Store：在 Windows 设置中搜索“App-Ausführungsaliase/App execution aliases”，关闭 `python.exe` 和 `python3.exe` 的商店别名，然后重新打开 CMD。
7. 若命令不可用，试 `py --version`。仍失败则重新运行安装器，选择 Modify 并确保 PATH 相关选项启用，或卸载后重装。企业电脑受管控时请联系 IT，不要绕过策略。

## 6. 下载和解压项目

推荐解压到个人可写目录，如 `C:\Users\你的用户名\Documents\me57md02`。不要放在 `C:\Program Files`，因为该目录通常需要管理员权限。右键 ZIP，选择“Alle extrahieren/全部解压”。在资源管理器地址栏点击并复制路径。CMD 中输入：

```bat
cd /d "C:\Users\你的用户名\Documents\me57md02"
```

## 7. 创建虚拟环境

```bat
python -m venv .venv
.venv\Scripts\activate
```

若只能使用 `py`：

```bat
py -m venv .venv
.venv\Scripts\activate
```

成功后命令行左侧出现 `(.venv)`。虚拟环境把本项目依赖与其他程序隔离。

## 8. 安装依赖

```bat
python -m pip install --upgrade pip
pip install -r requirements.txt
```

库用途：PyAutoGUI 控制鼠标键盘及 failsafe；Pyperclip 读写剪贴板；Pillow 处理图片；OpenCV 与 NumPy 做模板匹配；MSS 截取含负坐标的多屏区域；screeninfo 枚举显示器；PyGetWindow 查找和激活窗口；keyboard 监听 F8、Esc 与 Ctrl+Shift+Q；pywin32 提供 Windows 兼容支持；pytesseract 是可选 OCR 的 Python 接口；ctypes 与 tkinter 属于 Python 标准库。

常见安装问题：

- `pip` 不是命令：使用 `python -m pip install -r requirements.txt`。
- 没权限：确认项目在个人目录并使用虚拟环境，不要擅自提升管理员权限。
- 公司代理、SSL、杀毒软件拦截：联系 IT 获取批准的 Python 包源或离线安装流程，不要关闭企业安全控制。
- OpenCV 或 pywin32 失败：确认使用 64 位 Python 3.11，升级 pip 后重试；仍失败联系 IT。
- OCR 还要求单独安装 Tesseract OCR。默认 `ocr_enabled=false`，因此不是必需项。

## 9. Windows 三屏检查与 DPI 缩放

打开 Windows **Einstellungen > System > Anzeige**：点击“Identifizieren”查看 1、2、3；拖动图块使排列与实体一致；选择“Diese Anzeigen erweitern”；逐块查看“Skalierung”和“Anzeigeauflösung”。Samsung SMS24A450 应核对为 1920×1200，并在“Erweiterte Anzeige”中核对 60 Hz。

显示缩放把逻辑 UI 尺寸放大到 125% 或 150%。若进程不是 DPI-aware，Windows 会虚拟化坐标，导致 PyAutoGUI 截图和点击不一致。本项目启动最早阶段调用 Per-Monitor V2 DPI Awareness API，并逐级回退。仍建议参与自动化的屏幕临时设为 100%，注销/登录后重新校准。若企业策略不允许改缩放，请保持现状，运行校准，并且屏幕布局、分辨率或缩放一旦变化就重新校准。

## 10. 首次校准

双击 `start_calibration.bat`，或在已激活虚拟环境的 CMD 中运行：

```bat
python calibration.py
```

按提示依次把鼠标放到以下中心并按 F8：Position 10 的 Position 单元格、Position 10 的 Material 单元格、Position 20 的 Position 单元格、源页面标签、目标 Material 输入框、SAP Logo 左侧返回箭头、目标页面标签。工具用 Position 10/20 的 Y 差计算行高，保存窗口相对坐标、显示器布局、窗口矩形和时间。随后只移动鼠标、不点击，用 `YES` 确认。

若两个页面是同一 Business Client 主窗口的标签，先把 `same_window_tabs` 改为 `true`，并让源标题关键字能唯一识别主窗口。独立窗口保持 `false`。

## 11. 验证 config.json 与校准

用记事本打开 `config.json`。确认 `calibration.user_confirmed` 为 `true`，时间有效，`row_height` 为正数。再次运行校准可覆盖旧坐标。不要手工猜坐标。

## 12. Dry-run 测试

双击 `start_dry_run.bat`。它会强制把 `dry_run` 写回 `true`。Dry-run 会查窗口、复制读取单元格、验证 Position/Material、移动鼠标并打印计划，但不会点击目标输入框、不会粘贴、不会按 Enter、不会点击返回。注意：为了读取表格，它会发送 Ctrl+C，这属于只读操作。

观察 Position 10/20/30 是否匹配，鼠标是否到正确单元格、目标输入框和返回箭头，窗口标题是否唯一。若有任何偏差，不要正式运行。

## 13. 正式运行

先完成多次 Dry-run 和测试环境验证。用记事本把 `dry_run` 改为 `false`；双击 `start_automation.bat`。BAT 不会自动关闭 Dry-run，只有用户主动改配置才会正式执行。GUI 还会弹出风险确认并倒计时 10 秒。必须全程监督。

## 14. 紧急停止

- 按 `Esc`。
- 按 `Ctrl+Shift+Q`。
- 把鼠标快速移到 **主屏幕左上角**，触发 PyAutoGUI failsafe。
- 点击 GUI 红色“紧急停止”。

热键可能被企业安全软件或高权限窗口限制，因此不能只依赖一种停止方式。

## 15. config.json 逐项说明

- `dry_run`：默认 true；false 才允许真实目标操作。
- `step_mode`：每个 Material 正式处理前人工确认。
- `countdown_seconds`：启动倒计时，推荐 10。
- `source_window_keywords` / `target_window_keywords`：窗口标题必须包含的关键字；应保证唯一。
- `same_window_tabs`：同一主窗口标签模式。
- `positions`：手工 Position 列表。
- `auto_read`：false 使用列表；true 从起始值按步长生成。
- `start_position` / `position_step` / `max_position`：推荐 10、10、200。
- `max_items`：最大处理数量，默认 20。
- `material_regex`：默认仅 5 至 18 位数字，Material 始终是字符串并保留前导零。
- `read_retries`：失败后的额外重试上限；默认 2。
- `consecutive_missing_limit`：自动模式连续缺失终止阈值，默认 2。
- `enter_count`：默认 3。
- `enter_waits`：三次 Enter 的备用等待秒数。
- `page_timeout` / `stable_seconds`：状态检测超时和稳定持续时间。
- `click_pre_delay` / `item_delay`：点击前及每项目完成后延迟。
- `template_matching` / `template_threshold`：是否模板匹配及最低置信度。
- `ocr_enabled` / `ocr_min_confidence` / `tesseract_cmd`：可选 OCR、最低置信度和程序路径。
- `logs_path` / `screenshots_path` / `results_csv`：相对项目目录的输出位置。
- `coordinates`：全部为窗口相对坐标，只应由校准工具写入。
- `calibration`：行高、时间、窗口、显示器布局和确认状态。
- `back_search_region`：目标窗口左上方返回箭头模板搜索区域 `[x,y,w,h]`。
- `source_cell_capture_size`：OCR 截取宽高。
- `scroll_amount` / `max_scroll_attempts`：滚轮方向/幅度和最大滚动次数。每次滚动后程序逐行复制 Position，只有与期望值完全相同才读取同一行 Material。
- `require_layout_match`：显示器布局变化时拒绝运行，推荐 true。
- `move_only_in_dry_run`：保留的安全意图字段，Dry-run 始终只移动不执行目标点击。

## 16. 添加模板图片

使用 Windows 截图工具 `Win+Shift+S`，只框选控件本身，避免空白和敏感数据，保存 PNG 到 `templates`，文件名必须是 `back_button.png`、`material_field.png`、`source_table_header.png`。当前包内是占位图片，不会匹配。缩放、分辨率、SAP 主题、浏览器缩放或界面变化后应重截。返回箭头模板不得包含 SAP Logo，以降低误点风险。

## 17. OCR 备用方式

Ctrl+C 是首选。OCR 仅在安装 Tesseract OCR、配置 `tesseract_cmd` 并设置 `ocr_enabled=true` 后启用。识别结果必须满足数字正则且置信度达到阈值，否则停止。程序不会偷偷接受低置信度结果。OCR 对字体、缩放、抗锯齿很敏感，应先用测试数据验证。

## 18. 常见问题排查

- 点击偏移、错误屏幕、负坐标：确认 DPI、排列、窗口位置未变，重新校准。负坐标本身正常。
- 125% 缩放：尽量改为 100% 后注销登录并校准；不能改则保持缩放固定并校准。
- 找不到窗口：修改标题关键字；确保目标唯一、未最小化、权限级别一致。
- Ctrl+C 读不到：先手工确认单元格可复制；允许最多两次重试；可配置 OCR，但低置信度必停。
- 前导零丢失：不要把 Material 转成数字；程序全程使用字符串。
- SAP 加载慢、Enter 太快：提高 `page_timeout` 和 `enter_waits`。状态检测失败才使用备用等待。
- 返回按钮/模板失败：重截紧凑模板或重新校准返回箭头；最多重试一次。
- Position 40 不可见或滚动错行：程序会在每次滚动后逐行复制并验证 Position；达到 `max_scroll_attempts` 仍找不到就停止。若表格有合并行、可变行高或固定列失效，请人工滚动并重新校准。
- 杀毒软件拦截、BAT 不能运行：不要绕过策略；在 CMD 中运行对应 Python 命令并联系 IT。
- 中文路径问题：多数库支持；若第三方 OCR 有问题，改用短英文路径如 `C:\Tools\me57md02`。
- 突然停止：查看 `logs\automation.log`、`logs\results.csv` 和 `logs\screenshots`。
- 恢复默认配置：从原 ZIP 复制新的 `config.json`，然后必须重新校准。

## 19. 日志与隐私

日志包含时间、Position、Material、步骤、窗口相关错误、结果和等待信息；CSV 包含 Position、Material、起止时间、状态、错误原因。错误时保存全虚拟桌面截图，截图可能含敏感 SAP 数据。不要随意发送日志或截图。程序不记录密码，但全屏错误截图可能无意捕获其他窗口，请在运行前关闭敏感内容。

## 20. 安全注意事项

首次只运行 Dry-run；先在测试环境验证；不要无人值守；运行时不要碰鼠标键盘；不要关闭紧急停止；不要把密码写入配置；不要自动确认未知弹窗；若任何流程可能修改业务数据，立即停止并联系 SAP 管理员。程序不需要管理员权限，也不应绕过登录、权限、验证码或企业安全限制。

## 21. 已知限制和安全备用方案

桌面图像自动化无法通用读取浏览器输入框的实际值，代码只能验证剪贴板待粘贴值并依赖页面模板/状态；高风险环境应优先请 SAP 管理员启用并审核 SAP GUI Scripting，用控件 ID 读取值。表格滚动后会逐行复制 Position 并严格匹配，不会只按固定像素猜行；遇到可变行高、合并单元格或复制受限时会停止，人工滚动并重新校准是安全备用方案。未知弹窗没有通用、可靠且无副作用的探测方法，本项目不会自动确认。

## 22. 卸载

先关闭程序。删除 `.venv` 可移除项目依赖；删除整个 `me57md02` 可移除代码、配置、日志和截图。若要卸载 Python，在 Windows“Apps/Installierte Apps”中卸载对应 Python 版本。删除 Python 可能影响电脑上其他 Python 程序，请先向 IT 或其他使用者确认。
