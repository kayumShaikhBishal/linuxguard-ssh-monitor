#!/bin/bash
cd ~/linuxguard || exit 1
source venv/bin/activate

python3 -u app.py > app.log 2>&1 &
APP_PID=$!
python3 -u watcher.py > watcher.log 2>&1 &
WATCH_PID=$!

cleanup() {
    echo "Stopping Linuxguard..."
    kill $APP_PID $WATCH_PID 2>/dev/null
}
trap cleanup EXIT

echo "Dashboard and watcher started."
echo "Look below for the https://...trycloudflare.com link (add /try for the demo page)."
cloudflared tunnel --url http://localhost:5000
