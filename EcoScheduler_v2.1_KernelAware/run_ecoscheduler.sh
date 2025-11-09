#!/bin/bash
PROJECT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$PROJECT_DIR" || exit 1
if [ ! -d ".venv" ]; then
  echo "📦 Creating virtual environment..."
  python3 -m venv .venv || exit 1
fi
source .venv/bin/activate
pip install -r requirements.txt
if pgrep -f "python -m ecoscheduler_ai.daemon" >/dev/null; then
  echo "🧠 Daemon already running."
else
  echo "🚀 Starting EcoScheduler Daemon (kernel-aware)..."
  PYTHONPATH=. nohup python -m ecoscheduler_ai.daemon --log-level INFO > /tmp/ecoscheduler_daemon.log 2>&1 &
  echo "🧠 Daemon logs: /tmp/ecoscheduler_daemon.log"
  sleep 2
fi
echo "🌿 Opening Dashboard..."
streamlit run ecoscheduler_ai/ui/app.py --server.headless true &
sleep 3 && [ -f /mnt/c/Windows/System32/cmd.exe ] && /mnt/c/Windows/System32/cmd.exe /c start http://localhost:8501
wait
