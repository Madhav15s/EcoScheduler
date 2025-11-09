@echo off
setlocal
cd /d %~dp0
if not exist .venv (
  echo Creating virtual environment...
  python -m venv .venv || goto :eof
)
call .venv\Scripts\activate
pip show streamlit >nul 2>&1 || (
  echo Installing dependencies...
  pip install -r requirements.txt
)
wmic process where "CommandLine like '%%python -m ecoscheduler_ai.daemon%%'" get ProcessId >nul 2>&1
if errorlevel 1 (
  echo Starting EcoScheduler Daemon (kernel-aware)...
  set PYTHONPATH=.
  start "" /MIN cmd /c python -m ecoscheduler_ai.daemon --log-level INFO 1^> %TEMP%\ecoscheduler_daemon.log 2^>^&1
)
echo Opening Dashboard...
start http://localhost:8501
streamlit run ecoscheduler_ai/ui/app.py --server.headless true
