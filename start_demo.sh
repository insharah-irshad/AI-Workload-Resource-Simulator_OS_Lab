#!/usr/bin/env bash
# Starts the backend and the dashboard with one command. Stop everything with Ctrl+C.
cd "$(dirname "$0")" || exit 1
source venv/bin/activate

# Skip Streamlit's first-run email question (it would block the start on a fresh machine)
mkdir -p ~/.streamlit
[ -f ~/.streamlit/credentials.toml ] || printf '[general]\nemail = ""\n' > ~/.streamlit/credentials.toml

# Stop an old backend that may still be running from before
pkill -f "uvicorn api.main:app" 2>/dev/null
sleep 1

uvicorn api.main:app --port 8000 > /tmp/backend.log 2>&1 &
BACKEND=$!
trap 'kill $BACKEND 2>/dev/null' EXIT

echo "Starting backend..."
for i in $(seq 1 20); do
    python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health')" 2>/dev/null && break
    sleep 1
done
if ! python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health')" 2>/dev/null; then
    echo "Backend did not start. Last lines of the log:"
    tail -n 15 /tmp/backend.log
    exit 1
fi
echo "Backend is online. Starting the dashboard (it opens in your browser)..."
streamlit run frontend/app.py
