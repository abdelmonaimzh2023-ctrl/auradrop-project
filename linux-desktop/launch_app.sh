#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${AURADROP_PORT:-8090}"
URL="http://127.0.0.1:$PORT"
LOG_FILE="/tmp/auradrop_linux.log"
PID_FILE="/tmp/auradrop_linux.pid"

# Start server in background if port is not listening
if ! python3 -c "import socket; s=socket.socket(); s.settimeout(0.4); s.connect(('127.0.0.1', $PORT)); s.close()" 2>/dev/null; then
  nohup python3 "$PROJECT_DIR/server.py" --port "$PORT" > "$LOG_FILE" 2>&1 &
  echo $! > "$PID_FILE"
  for _ in {1..20}; do
    if python3 -c "import socket; s=socket.socket(); s.settimeout(0.3); s.connect(('127.0.0.1', $PORT)); s.close()" 2>/dev/null; then
      break
    fi
    sleep 0.2
  done
fi

# Launch in standalone Desktop App mode if Chromium-based browser is available
for browser in google-chrome chromium chromium-browser brave-browser microsoft-edge vivaldi; do
  if command -v "$browser" >/dev/null 2>&1; then
    exec "$browser" --app="$URL" --new-window --class=AuraDrop >/dev/null 2>&1 &
    exit 0
  fi
done

# Fallback to default browser
if command -v xdg-open >/dev/null 2>&1; then
  xdg-open "$URL" >/dev/null 2>&1 &
elif command -v firefox >/dev/null 2>&1; then
  firefox --new-window "$URL" >/dev/null 2>&1 &
fi
