#!/data/data/com.termux/files/usr/bin/bash
set -e

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "=========================================="
echo "  AuraDrop Pro - Termux Uninstaller"
echo "=========================================="

pkill -f "$PROJECT_DIR/server.py" 2>/dev/null || true
if command -v termux-wake-unlock >/dev/null 2>&1; then
  termux-wake-unlock 2>/dev/null || true
fi

rm -rf "$PROJECT_DIR/.auradrop_data"
echo "[+] Stopped server and cleared temporary data."

printf "Delete %s/shared_files too? (y/N): " "$PROJECT_DIR"
read -r ans
if [ "$ans" = "y" ] || [ "$ans" = "Y" ]; then
  rm -rf "$PROJECT_DIR/shared_files"
  echo "[+] Removed shared_files."
fi

echo "[OK] AuraDrop Termux uninstalled."
