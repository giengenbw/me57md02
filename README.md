<p align="center">
  <img src="assets/logo.png" alt="me57md02" width="128" />
</p>

<h1 align="center">me57md02</h1>

<p align="center">Internal Windows desktop tool that copies a material number from the SAP screen &quot;Bestellung anlegen&quot; into &quot;Einzelplanung -mehrstufig-&quot; and returns. It runs in dry-run unless the operator turns that off.</p>

<p align="center">
  <a href="#readme-en"><img alt="English" src="https://img.shields.io/badge/English-EN-0F766E?style=for-the-badge" /></a>
  <a href="#readme-de"><img alt="Deutsch" src="https://img.shields.io/badge/Deutsch-DE-0F766E?style=for-the-badge" /></a>
  <a href="#readme-zh"><img alt="中文" src="https://img.shields.io/badge/%E4%B8%AD%E6%96%87-ZH-0F766E?style=for-the-badge" /></a>
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img alt="version" src="https://img.shields.io/badge/version-n%2Fa-0F172A?style=flat-square" />
  <img alt="status" src="https://img.shields.io/badge/status-internal-B45309?style=flat-square" />
</p>

<a id="readme-en"></a>

## English

### Overview

me57md02 is an attended desktop automation for a German Windows UI. The operator opens the source screen (the create-purchase-order window used from ME57, matched by the title keyword `Bestellung anlegen`) and the target screen (MD02 multi-level single-item planning, matched by `Einzelplanung` and `mehrstufig`). The program reads Position and Material from the source table, pastes Material into the target field, sends Enter the configured number of times (default 3), and clicks the back arrow.

It does not log on, bypass authorizations or a captcha, save a purchase order, or change quantity, price, delivery date, or plant. It does not confirm unknown dialogs. A wrong coordinate, a delayed screen, or an unexpected popup can still cause a wrong click, so a person must watch the run. Prove it in a test client or another session with no business effect before any real use.

### What it does

1. Activate the source window and check Position 10.
2. Copy the Material cell with Ctrl+C. The value stays a string so leading zeros remain, and it must match `material_regex` (default `^\d{5,18}$`).
3. Activate the target window, or the calibrated tab when `same_window_tabs` is true.
4. Clear the Material field and paste. Then send Enter, waiting until the screen is stable or until the fallback delay in `enter_waits`.
5. Find the back arrow by template, or use the calibrated point relative to the window.
6. Return to the source window and continue with the next position until `max_items`, `max_position`, a missing-row limit, or an error.
7. Write `logs/automation.log`, `logs/results.csv`, and, on error, a full virtual-desktop screenshot under `logs/screenshots`.

Clicks are stored as offsets from the current window origin, not as fixed screen points. The program enables per-monitor DPI awareness on startup and refuses to click outside the target window. `require_layout_match` (default true) stops the run when the monitor layout no longer matches calibration.

Dry-run still sends Ctrl+C so it can read cells. It moves the pointer and prints the plan. It does not click the target field, paste, press Enter, or click Back. `start_dry_run.bat` forces `dry_run` back to true before launch. `start_automation.bat` does not change that flag.

### Repository layout

- `main.py` — status window, countdown, start / pause / resume / emergency stop
- `sap_automation.py` — the screen sequence
- `calibration.py` — records window-relative points; launched by `start_calibration.bat`
- `config.json` — switches, window keywords, position list, waits, and coordinates
- `safety_helper.py`, `window_helper.py`, `monitor_helper.py`, `image_helper.py`
- `requirements.txt` — pinned Python packages
- `templates/` — `back_button.png`, `material_field.png`, `source_table_header.png`, plus `templates/README.txt`. The images shipped here are placeholders and do not match a live SAP theme
- `start_calibration.bat`, `start_dry_run.bat`, `start_automation.bat`

### Requirements

- Windows 10 or 11 with the German UI strings used by the window titles above. The project notes target Python 3.11. `requirements.txt` pins PyAutoGUI, Pyperclip, Pillow, OpenCV, NumPy, MSS, screeninfo, PyGetWindow, keyboard, pywin32 (Windows only), and pytesseract.
- The same integrity level for SAP and for this program. A standard-rights process cannot drive an elevated SAP window. Do not raise this tool to administrator to work around that.
- SAP GUI Scripting is not used. If the site can enable it, a script against control ids is a safer alternative to image clicks; this repository does not include that script.
- Tesseract is optional and only used when `ocr_enabled` is true. The default is false. OCR results below `ocr_min_confidence` stop the run.

### Quick start

Install Python 3.11 for Windows and enable **Add Python to PATH**. If `python` opens the Microsoft Store, turn off the `python.exe` and `python3.exe` app execution aliases, or call `py`. Unpack the project in a user-writable folder, not under `C:\Program Files`.

```bat
cd /d "C:\path\to\me57md02"
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Before calibration: open both SAP screens in their starting state, use "Diese Anzeigen erweitern" if several monitors are attached, and close windows that cover SAP. The original notes were written for three displays and recommend 100 percent scaling. If policy forbids that change, keep scaling fixed and recalibrate whenever layout, resolution, or scaling changes.

```bat
python calibration.py
```

Or double-click `start_calibration.bat`. Place the pointer and press F8 on the Position and Material cells for positions 10 and 20, the source tab, the target Material field, the back arrow to the left of the SAP logo, and the target tab. Confirm the hover check with `YES`. Then check that `calibration.user_confirmed` is true and `row_height` is positive. Do not type coordinates by hand.

Replace the placeholder PNGs in `templates/` with tight captures of the control only, as described in `templates/README.txt`. Recapture after a theme, resolution, or scaling change. The back-arrow image must not include the SAP logo.

Run several dry-runs:

```bat
start_dry_run.bat
```

Only after those match the expected cells, set `dry_run` to false in `config.json` and start `start_automation.bat`. The window asks for confirmation and counts down (`countdown_seconds`, default 10). With `step_mode` true, each material waits for a person.

Stop with Esc, Ctrl+Shift+Q, the pointer in the top-left corner of the primary display (PyAutoGUI fail-safe), or the emergency-stop button. One of these can be blocked by security software or by a higher-integrity window, so do not rely on a single method.

### Notes

- Default processing uses the `positions` list while `auto_read` is false. With `auto_read` true, positions run from `start_position` by `position_step` up to `max_position` (defaults 10, 10, and 200) and stop after `consecutive_missing_limit` misses. `max_items` defaults to 20.
- Scrolling copies each visible Position and accepts a row only when the copied value equals the expected position. Merged cells, variable row height, or a copy that SAP refuses will stop the run.
- Logs contain position, material, step, and error text. Error screenshots can include anything visible on the virtual desktop. Do not send logs or screenshots outside the team that already handles that SAP data. The program does not store a password; do not put one in `config.json`.
- This repository has no `LICENSE` file.

<a id="readme-de"></a>

## Deutsch

### Überblick

me57md02 ist eine beaufsichtigte Desktop-Automatisierung für eine deutsche Windows-Oberfläche. Die bedienende Person öffnet die Quellseite (das Fenster „Bestellung anlegen“, wie es aus ME57 verwendet wird, erkannt am Titelstichwort `Bestellung anlegen`) und die Zielseite (mehrstufige Einzelplanung MD02, erkannt an `Einzelplanung` und `mehrstufig`). Das Programm liest Position und Material aus der Quelltabelle, fügt Material ins Zielfeld ein, sendet Enter in der konfigurierten Anzahl (Vorgabe 3) und klickt den Rückwärtspfeil.

Es meldet sich nicht an, umgeht keine Berechtigung und kein Captcha, sichert keine Bestellung und ändert weder Menge, Preis, Liefertermin noch Werk. Unbekannte Dialoge werden nicht bestätigt. Eine falsche Koordinate, eine verzögerte Seite oder ein unerwartetes Fenster kann trotzdem einen Fehlklick auslösen. Eine Person muss den Lauf beobachten. Vor einem echten Einsatz ist der Ablauf in einem Testmandanten oder einer Sitzung ohne Geschäftswirkung nachzuweisen.

### Funktionsumfang

1. Quellfenster aktivieren und Position 10 prüfen.
2. Die Materialzelle mit Strg+C kopieren. Der Wert bleibt eine Zeichenkette, damit führende Nullen erhalten bleiben, und muss `material_regex` entsprechen (Vorgabe `^\d{5,18}$`).
3. Zielfenster aktivieren oder, wenn `same_window_tabs` wahr ist, die kalibrierte Registerkarte.
4. Das Materialfeld leeren und einfügen. Danach Enter senden und warten, bis die Seite stabil ist oder die Ersatzwartezeit in `enter_waits` abgelaufen ist.
5. Den Rückwärtspfeil per Vorlage suchen oder den kalibrierten Punkt relativ zum Fenster verwenden.
6. Zum Quellfenster zurückkehren und mit der nächsten Position fortfahren, bis `max_items`, `max_position`, die Grenze fehlender Zeilen oder ein Fehler erreicht ist.
7. `logs/automation.log`, `logs/results.csv` und bei einem Fehler eine Aufnahme des gesamten virtuellen Desktops unter `logs/screenshots` schreiben.

Klicks werden als Abstand vom aktuellen Fensterursprung gespeichert, nicht als feste Bildschirmpunkte. Das Programm setzt beim Start die DPI-Wahrnehmung je Monitor und klickt nicht außerhalb des Zielfensters. `require_layout_match` (Vorgabe wahr) bricht ab, wenn die Monitoranordnung nicht mehr zur Kalibrierung passt.

Der Trockenlauf sendet weiterhin Strg+C, damit Zellen gelesen werden können. Er bewegt den Zeiger und gibt den Plan aus. Er klickt das Zielfeld nicht, fügt nicht ein, drückt kein Enter und klickt nicht Zurück. `start_dry_run.bat` setzt `dry_run` vor dem Start auf wahr. `start_automation.bat` ändert dieses Kennzeichen nicht.

### Repository-Struktur

- `main.py` — Statusfenster, Countdown, Start / Pause / Fortsetzen / Not-Aus
- `sap_automation.py` — die Bildschirmfolge
- `calibration.py` — zeichnet fensterrelative Punkte auf; Start über `start_calibration.bat`
- `config.json` — Schalter, Fenstertitel, Positionsliste, Wartezeiten und Koordinaten
- `safety_helper.py`, `window_helper.py`, `monitor_helper.py`, `image_helper.py`
- `requirements.txt` — festgeschriebene Python-Pakete
- `templates/` — `back_button.png`, `material_field.png`, `source_table_header.png` sowie `templates/README.txt`. Die mitgelieferten Bilder sind Platzhalter und treffen kein lebendes SAP-Thema
- `start_calibration.bat`, `start_dry_run.bat`, `start_automation.bat`

### Voraussetzungen

- Windows 10 oder 11 mit den deutschen Oberflächentexten der oben genannten Fenstertitel. Die Projektnotizen zielen auf Python 3.11. `requirements.txt` legt PyAutoGUI, Pyperclip, Pillow, OpenCV, NumPy, MSS, screeninfo, PyGetWindow, keyboard, pywin32 (nur Windows) und pytesseract fest.
- Dieselbe Integritätsebene für SAP und für dieses Programm. Ein Prozess mit Standardrechten kann ein erhöhtes SAP-Fenster nicht steuern. Dieses Werkzeug nicht deshalb als Administrator starten.
- SAP GUI Scripting wird nicht verwendet. Wenn der Standort es freigeben kann, ist ein Skript auf Steuerelement-IDs die sicherere Alternative zu Bildklicks; dieses Repository enthält dieses Skript nicht.
- Tesseract ist optional und wird nur bei `ocr_enabled` wahr verwendet. Die Vorgabe ist falsch. OCR-Ergebnisse unter `ocr_min_confidence` beenden den Lauf.

### Schnellstart

Python 3.11 für Windows installieren und **Add Python to PATH** aktivieren. Öffnet `python` den Microsoft Store, die App-Ausführungsaliase für `python.exe` und `python3.exe` ausschalten oder `py` verwenden. Das Projekt in einen vom Benutzer beschreibbaren Ordner entpacken, nicht unter `C:\Program Files`.

```bat
cd /d "C:\path\to\me57md02"
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Vor der Kalibrierung beide SAP-Bilder im Ausgangszustand öffnen, bei mehreren Monitoren „Diese Anzeigen erweitern“ verwenden und Fenster schließen, die SAP verdecken. Die ursprünglichen Notizen wurden für drei Bildschirme geschrieben und empfehlen 100 Prozent Skalierung. Verbietet die Richtlinie diese Änderung, die Skalierung fest lassen und bei jeder Änderung von Anordnung, Auflösung oder Skalierung neu kalibrieren.

```bat
python calibration.py
```

Oder `start_calibration.bat` doppelklicken. Den Zeiger setzen und F8 drücken auf den Positions- und Materialzellen der Positionen 10 und 20, der Quellregisterkarte, dem Ziel-Materialfeld, dem Rückwärtspfeil links vom SAP-Logo und der Zielregisterkarte. Die Schwebprüfung mit `YES` bestätigen. Danach prüfen, dass `calibration.user_confirmed` wahr ist und `row_height` positiv. Koordinaten nicht von Hand eintragen.

Die Platzhalter-PNGs in `templates/` durch enge Ausschnitte nur des Steuerelements ersetzen, wie in `templates/README.txt` beschrieben. Nach Thema, Auflösung oder Skalierung neu aufnehmen. Das Bild des Rückwärtspfeils darf das SAP-Logo nicht enthalten.

Mehrere Trockenläufe:

```bat
start_dry_run.bat
```

Erst wenn diese die erwarteten Zellen treffen, `dry_run` in `config.json` auf false setzen und `start_automation.bat` starten. Das Fenster verlangt eine Bestätigung und zählt herunter (`countdown_seconds`, Vorgabe 10). Bei `step_mode` wahr wartet jedes Material auf eine Person.

Anhalten mit Esc, Strg+Umschalt+Q, dem Zeiger in der linken oberen Ecke des Hauptbildschirms (PyAutoGUI-Failsafe) oder der Not-Aus-Schaltfläche. Eines davon kann durch Sicherheitssoftware oder ein Fenster höherer Integrität blockiert sein. Nicht nur ein Verfahren vorsehen.

### Hinweise

- Solange `auto_read` falsch ist, gilt die Liste `positions`. Bei `auto_read` wahr laufen die Positionen von `start_position` in Schritten `position_step` bis `max_position` (Vorgaben 10, 10 und 200) und enden nach `consecutive_missing_limit` Fehlversuchen. `max_items` ist vorgabemäßig 20.
- Beim Blättern wird jede sichtbare Position kopiert. Eine Zeile gilt nur, wenn der kopierte Wert der erwarteten Position entspricht. Verbundene Zellen, variable Zeilenhöhe oder eine von SAP verweigerte Kopie beenden den Lauf.
- Protokolle enthalten Position, Material, Schritt und Fehlertext. Fehleraufnahmen können alles zeigen, was auf dem virtuellen Desktop sichtbar ist. Protokolle und Aufnahmen nicht außerhalb des Teams weitergeben, das diese SAP-Daten bereits bearbeitet. Das Programm speichert kein Kennwort; keines in `config.json` eintragen.
- Dieses Repository enthält keine `LICENSE`-Datei.

<a id="readme-zh"></a>

## 中文

### 概述

me57md02 是在德文 Windows 界面上、必须有人值守的桌面自动化。操作者先打开源画面（从 ME57 进入的“创建采购订单”窗口，标题关键字为 `Bestellung anlegen`）和目标画面（MD02 多级单项计划，标题关键字为 `Einzelplanung` 和 `mehrstufig`）。程序从源表格读取 Position 和 Material，把 Material 粘贴到目标字段，按配置次数按 Enter（默认 3 次），再点击返回箭头。

它不会登录，不会绕过权限或验证码，不会保存采购订单，也不会修改数量、价格、交期或工厂。它不会自动确认未知弹窗。坐标错误、画面延迟或意外窗口仍可能造成误点，因此运行期间必须有人监督。在任何正式使用之前，先在测试客户端或没有业务影响的会话中验证。

### 功能

1. 激活源窗口并核对 Position 10。
2. 用 Ctrl+C 复制 Material 单元格。数值始终按字符串处理以保留前导零，并且必须匹配 `material_regex`（默认 `^\d{5,18}$`）。
3. 激活目标窗口；当 `same_window_tabs` 为 true 时，改为已校准的标签。
4. 清空 Material 字段并粘贴。然后按 Enter，等到画面稳定，或等到 `enter_waits` 中的备用延时结束。
5. 优先用模板寻找返回箭头，失败时使用相对窗口的校准点。
6. 回到源窗口，处理下一行，直到达到 `max_items`、`max_position`、连续缺失上限或出错。
7. 写入 `logs/automation.log`、`logs/results.csv`；出错时在 `logs/screenshots` 保存整幅虚拟桌面截图。

点击坐标保存为相对当前窗口原点的偏移，而不是固定屏幕点。程序启动时启用按监视器的 DPI 感知，并且不会点击目标窗口以外的位置。`require_layout_match`（默认 true）在显示器布局与校准时不一致时拒绝运行。

演练模式仍会发送 Ctrl+C 以读取单元格。它会移动鼠标并打印计划，但不会点击目标输入框、不会粘贴、不会按 Enter、也不会点击返回。`start_dry_run.bat` 会在启动前把 `dry_run` 写回 true。`start_automation.bat` 不会改这个开关。

### 仓库结构

- `main.py` — 状态窗口、倒计时，以及开始、暂停、继续和紧急停止
- `sap_automation.py` — 画面步骤
- `calibration.py` — 记录相对窗口的坐标；由 `start_calibration.bat` 启动
- `config.json` — 开关、窗口关键字、位置列表、等待时间和坐标
- `safety_helper.py`、`window_helper.py`、`monitor_helper.py`、`image_helper.py`
- `requirements.txt` — 固定版本的 Python 包
- `templates/` — `back_button.png`、`material_field.png`、`source_table_header.png` 以及 `templates/README.txt`。随附图片是占位图，不能匹配实际 SAP 主题
- `start_calibration.bat`、`start_dry_run.bat`、`start_automation.bat`

### 环境要求

- Windows 10 或 11，并使用上述窗口标题中的德文界面文字。项目说明面向 Python 3.11。`requirements.txt` 固定了 PyAutoGUI、Pyperclip、Pillow、OpenCV、NumPy、MSS、screeninfo、PyGetWindow、keyboard、pywin32（仅 Windows）和 pytesseract。
- SAP 与本程序必须处于同一完整性级别。普通权限进程无法控制以管理员身份运行的 SAP 窗口。不要为此把本工具提升为管理员。
- 本程序不使用 SAP GUI Scripting。如果现场可以启用它，针对控件 ID 的脚本比图像点击更稳妥；本仓库不包含该脚本。
- Tesseract 是可选项，仅在 `ocr_enabled` 为 true 时使用。默认是 false。OCR 置信度低于 `ocr_min_confidence` 时会停止。

### 快速开始

安装 Windows 版 Python 3.11，并勾选 **Add Python to PATH**。如果 `python` 打开的是 Microsoft Store，请关闭 `python.exe` 和 `python3.exe` 的应用执行别名，或改用 `py`。把项目解压到用户可写目录，不要放在 `C:\Program Files`。

```bat
cd /d "C:\path\to\me57md02"
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

校准前：两个 SAP 画面都处于初始状态；多显示器时使用“Diese Anzeigen erweitern”；关掉挡住 SAP 的窗口。原始说明按三块屏幕编写，并建议暂时使用 100% 缩放。若策略不允许修改缩放，就保持缩放不变，并在排列、分辨率或缩放变化后重新校准。

```bat
python calibration.py
```

或双击 `start_calibration.bat`。把鼠标依次放到 Position 10 和 20 的 Position 与 Material 单元格、源页面标签、目标 Material 输入框、SAP Logo 左侧返回箭头、目标页面标签上，并按 F8。悬停检查时输入 `YES`。然后确认 `calibration.user_confirmed` 为 true，且 `row_height` 为正数。不要手工填写坐标。

按 `templates/README.txt` 的要求，用只包含控件本身的截图替换 `templates/` 中的占位 PNG。主题、分辨率或缩放变化后重新截取。返回箭头图片不得包含 SAP Logo。

多次演练：

```bat
start_dry_run.bat
```

只有演练与预期单元格一致后，才把 `config.json` 中的 `dry_run` 改为 false，再运行 `start_automation.bat`。窗口会要求确认并倒计时（`countdown_seconds`，默认 10）。`step_mode` 为 true 时，每个 Material 都等待人工确认。

可用 Esc、Ctrl+Shift+Q、把鼠标快速移到主屏幕左上角（PyAutoGUI failsafe）或界面上的紧急停止按钮中止。企业安全软件或更高完整性的窗口可能挡住其中某一种方式，因此不能只依赖一种停止方法。

### 说明

- `auto_read` 为 false 时使用 `positions` 列表。为 true 时，从 `start_position` 按 `position_step` 递增到 `max_position`（默认 10、10 和 200），并在连续缺失达到 `consecutive_missing_limit` 后停止。`max_items` 默认 20。
- 滚动后会逐行复制可见的 Position，只有复制值与期望 Position 完全相同才读取同一行的 Material。合并单元格、可变行高，或 SAP 拒绝复制时，程序会停止。
- 日志包含 Position、Material、步骤和错误文本。错误截图可能含有虚拟桌面上的任何可见内容。不要把日志或截图发给原本无权接触这些 SAP 数据的人。程序不保存密码；不要把密码写入 `config.json`。
- 本仓库没有 `LICENSE` 文件。
