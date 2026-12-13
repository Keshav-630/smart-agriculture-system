@echo off
cd /d "%~dp0"
start "Smart Agriculture - backend" cmd /k "cd backend && python -m pip install -q -r requirements.txt && python app.py"
start "Smart Agriculture - website" cmd /k "cd frontend && (if not exist node_modules npm install) && npm run dev -- --open"
