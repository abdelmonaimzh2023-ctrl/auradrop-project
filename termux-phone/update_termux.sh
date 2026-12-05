#!/data/data/com.termux/files/usr/bin/bash
set -e

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
SOURCE="${1:-}"

echo "=========================================="
echo "  AuraDrop Pro - Termux Updater"
echo "=========================================="

pkill -f "$PROJECT_DIR/server.py" 2>/dev/null || true

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

if [[ "$SOURCE" == http://* || "$SOURCE" == https://* ]]; then
  echo "[*] Downloading termux-kit.zip from $SOURCE..."
  curl -fsSL "${SOURCE%/}/api/termux-kit.zip" -o "$TMP_DIR/update.zip"
elif [ -n "$SOURCE" ] && [ -f "$SOURCE" ]; then
  cp "$SOURCE" "$TMP_DIR/update.zip"
elif [ -f "$HOME/storage/downloads/AuraDrop-Project-AllDevices.zip" ]; then
  cp "$HOME/storage/downloads/AuraDrop-Project-AllDevices.zip" "$TMP_DIR/update.zip"
else
  echo "[!] Provide a local ZIP path or your PC server URL:"
  echo "    bash update_termux.sh http://192.168.x.x:8095"
  exit 1
fi

unzip -q -o "$TMP_DIR/update.zip" -d "$TMP_DIR/ext"
if [ -d "$TMP_DIR/ext/termux-phone" ]; then
  cp -a "$TMP_DIR/ext/termux-phone/." "$PROJECT_DIR/"
elif [ -d "$TMP_DIR/ext/auradrop-project/termux-phone" ]; then
  cp -a "$TMP_DIR/ext/auradrop-project/termux-phone/." "$PROJECT_DIR/"
else
  echo "[!] Invalid archive structure."
  exit 1
fi

chmod +x "$PROJECT_DIR/server.py" "$PROJECT_DIR/setup_termux.sh" "$PROJECT_DIR/start_server.sh" "$PROJECT_DIR/update_termux.sh" "$PROJECT_DIR/uninstall_termux.sh"
echo "[OK] Termux updated! Start with: bash $PROJECT_DIR/start_server.sh"
