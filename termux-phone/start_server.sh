#!/data/data/com.termux/files/usr/bin/bash
set -e

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
PORT="${1:-8080}"
PIN="${2:-}"

if command -v termux-wake-lock >/dev/null 2>&1; then
  termux-wake-lock || true
  echo "[+] Termux wake-lock enabled (keeps server active with screen off)"
fi

IP=$(python3 -c "import socket; s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.settimeout(0.5); s.connect(('8.8.8.8',80)); print(s.getsockname()[0]); s.close()" 2>/dev/null || echo "127.0.0.1")
URL="http://${IP}:${PORT}"

if command -v qrencode >/dev/null 2>&1; then
  echo ""
  echo "Scan this QR code from your Linux PC or another phone:"
  qrencode -t ANSIUTF8 "$URL" || true
fi

if [ -n "$PIN" ]; then
  python3 "$PROJECT_DIR/server.py" --port "$PORT" --pin "$PIN"
else
  python3 "$PROJECT_DIR/server.py" --port "$PORT"
fi
