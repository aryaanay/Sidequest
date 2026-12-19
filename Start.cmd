@echo off
cd /d "%~dp0"
if not exist "C:\Python313\pythonw.exe" (
  echo Sidequest needs Python 3.13 at C:\Python313.
  pause
  exit /b 1
)
start "" "C:\Python313\pythonw.exe" -B "%~dp0margin.py"
