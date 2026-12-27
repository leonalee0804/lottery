@echo off
cd /d "%~dp0"
python update_data.py
if errorlevel 1 (echo update failed & pause & exit /b 1)
git add data.json
git commit -m "update data" || (echo no change & exit /b 0)
git pull --rebase origin main
git push origin main
