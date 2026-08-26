@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (set "PY=.venv\Scripts\python.exe") else (set "PY=python")
"%PY%" -c "import json,pathlib;p=pathlib.Path('config.json');d=json.loads(p.read_text(encoding='utf-8'));d['dry_run']=True;p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')"
"%PY%" main.py
pause
