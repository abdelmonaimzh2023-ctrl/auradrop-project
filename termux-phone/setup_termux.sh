#!/data/data/com.termux/files/usr/bin/bash
set -e

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
ICON_DIR="$PROJECT_DIR/web/assets/icons"

echo "=========================================="
echo "  AuraDrop Pro Termux First-Time Setup"
echo "=========================================="

mkdir -p "$ICON_DIR" "$PROJECT_DIR/shared_files/Guest_Uploads" "$PROJECT_DIR/shared_files/Vault"

if command -v pkg >/dev/null 2>&1; then
  pkg update -y
  pkg install -y python curl qrencode tesseract || pkg install -y python curl
fi

if command -v termux-setup-storage >/dev/null 2>&1; then
  echo "[*] Requesting Android storage access (grant permission if prompted)..."
  termux-setup-storage || true
fi

echo "[*] Downloading custom SVG icons..."
ICONS="zap:app-logo upload-cloud:upload download:download folder:folder folder-plus:folder-plus file-text:file image:image film:video music:audio clipboard-list:clipboard copy:copy trash-2:trash search:search refresh-cw:refresh wifi:wifi sun-moon:sun lock:lock plus:plus send:send smartphone:smartphone link:link terminal:terminal shield:shield scan-text:ocr play:play"
for pair in $ICONS; do
  src="${pair%%:*}"
  dst="${pair##*:}"
  curl -fsSL --connect-timeout 5 "https://unpkg.com/lucide-static@latest/icons/${src}.svg" -o "$ICON_DIR/${dst}.svg" 2>/dev/null || true
done

chmod +x "$PROJECT_DIR/server.py" "$PROJECT_DIR/start_server.sh"

echo ""
echo "Setup complete! Start the server anytime with:"
echo "  bash $PROJECT_DIR/start_server.sh"

if command -v g++ >/dev/null 2>&1 && [ -f "$PROJECT_DIR/native/fast_engine.cpp" ]; then
  g++ -O3 -shared -fPIC "$PROJECT_DIR/native/fast_engine.cpp" -o "$PROJECT_DIR/native/libaurafast.so" && echo "[+] Compiled C++17 native accelerator"
fi
