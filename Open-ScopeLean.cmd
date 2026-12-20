@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -X utf8 -m scripts.stage1_ui --open
) else if exist "%USERPROFILE%\AppData\Local\Programs\Python\Python314\python.exe" (
    "%USERPROFILE%\AppData\Local\Programs\Python\Python314\python.exe" -X utf8 -m scripts.stage1_ui --open
) else (
    py -3 -X utf8 -m scripts.stage1_ui --open
)
if errorlevel 1 pause
