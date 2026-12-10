@echo off
cd /d "%~dp0"
docker compose up -d --wait || (echo Abre Docker Desktop e intenta de nuevo & pause & exit /b 1)
python -m pip install -q -r requirements.txt
start "" http://127.0.0.1:5000
python web.py --motor postgres
pause
