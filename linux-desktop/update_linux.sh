#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ZIP_PATH="${1:-$HOME/Downloads/AuraDrop-Project-AllDevices.zip}"

echo "=========================================="
echo "  AuraDrop Pro - Linux Updater"
echo "=========================================="

if [ ! -f "$ZIP_PATH" ]; then
  echo "[!] Archive not found: $ZIP_PATH"
  echo "Usage: bash update_linux.sh /path/to/AuraDrop-Project-AllDevices.zip"
  exit 1
fi

echo "[*] Stopping running AuraDrop server..."
if [ -f "/tmp/auradrop_linux.pid" ]; then
  kill "$(cat /tmp/auradrop_linux.pid)" 2>/dev/null || true
  rm -f /tmp/auradrop_linux.pid
fi
pkill -f "$PROJECT_DIR/server.py" 2>/dev/null || true

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

unzip -q -o "$ZIP_PATH" -d "$TMP_DIR"
if [ ! -d "$TMP_DIR/auradrop-project/linux-desktop" ]; then
  echo "[!] Invalid archive structure."
  exit 1
fi

cp -a "$TMP_DIR/auradrop-project/linux-desktop/." "$PROJECT_DIR/"
echo "[+] Updated linux-desktop files (shared files & config preserved)."

bash "$PROJECT_DIR/install_linux.sh"
