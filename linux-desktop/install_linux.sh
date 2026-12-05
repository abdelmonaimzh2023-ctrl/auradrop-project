#!/usr/bin/env bash
set -euo pipefail

APP_NAME="AuraDrop"
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ICON_DIR="$PROJECT_DIR/web/assets/icons"
ANIM_DIR="$PROJECT_DIR/web/assets/animations"
LOCAL_APPS="$HOME/.local/share/applications"
LOCAL_ICONS="$HOME/.local/share/icons/hicolor/scalable/apps"
PIXMAPS_DIR="$HOME/.local/share/icons"
PORT="${AURADROP_PORT:-8090}"

echo "=========================================="
echo "  AuraDrop Linux First-Time Setup"
echo "=========================================="

mkdir -p "$ICON_DIR" "$ANIM_DIR" "$LOCAL_APPS" "$LOCAL_ICONS" "$HOME/AuraDrop_Shared"

# 1. Check Python 3
if ! command -v python3 >/dev/null 2>&1; then
  echo "[!] Python 3 is required. Install it with: sudo apt install python3"
  exit 1
fi

# 2. Dedicated URL per custom icon (Lucide CDN)
declare -A ICON_URLS=(
  ["app-logo"]="https://unpkg.com/lucide-static@latest/icons/zap.svg"
  ["upload"]="https://unpkg.com/lucide-static@latest/icons/upload-cloud.svg"
  ["download"]="https://unpkg.com/lucide-static@latest/icons/download.svg"
  ["folder"]="https://unpkg.com/lucide-static@latest/icons/folder.svg"
  ["folder-plus"]="https://unpkg.com/lucide-static@latest/icons/folder-plus.svg"
  ["file"]="https://unpkg.com/lucide-static@latest/icons/file-text.svg"
  ["image"]="https://unpkg.com/lucide-static@latest/icons/image.svg"
  ["video"]="https://unpkg.com/lucide-static@latest/icons/film.svg"
  ["audio"]="https://unpkg.com/lucide-static@latest/icons/music.svg"
  ["clipboard"]="https://unpkg.com/lucide-static@latest/icons/clipboard-list.svg"
  ["copy"]="https://unpkg.com/lucide-static@latest/icons/copy.svg"
  ["trash"]="https://unpkg.com/lucide-static@latest/icons/trash-2.svg"
  ["search"]="https://unpkg.com/lucide-static@latest/icons/search.svg"
  ["refresh"]="https://unpkg.com/lucide-static@latest/icons/refresh-cw.svg"
  ["wifi"]="https://unpkg.com/lucide-static@latest/icons/wifi.svg"
  ["sun"]="https://unpkg.com/lucide-static@latest/icons/sun-moon.svg"
  ["lock"]="https://unpkg.com/lucide-static@latest/icons/lock.svg"
  ["plus"]="https://unpkg.com/lucide-static@latest/icons/plus.svg"
  ["send"]="https://unpkg.com/lucide-static@latest/icons/send.svg"
  ["smartphone"]="https://unpkg.com/lucide-static@latest/icons/smartphone.svg"
  ["link"]="https://unpkg.com/lucide-static@latest/icons/link.svg"
)

download_asset() {
  local url="$1"
  local dest="$2"
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL --connect-timeout 6 --max-time 15 "$url" -o "$dest" && return 0
  elif command -v wget >/dev/null 2>&1; then
    wget -q --timeout=10 -O "$dest" "$url" && return 0
  fi
  return 1
}

if [[ "${1:-}" == "--online-icons" || "${2:-}" == "--online-icons" ]]; then
echo "[*] Downloading custom icons from individual URLs..."
for name in "${!ICON_URLS[@]}"; do
  url="${ICON_URLS[$name]}"
  dest="$ICON_DIR/${name}.svg"
  if download_asset "$url" "$dest"; then
    echo "  [+] $name.svg <- $url"
  else
    echo "  [!] Offline or unreachable ($url), keeping local fallback for $name.svg"
  fi
done

else
  echo "[*] Using bundled offline icons (zero internet required)"
fi

# 3. Setup Animation Assets
echo "[*] Setting up animation assets..."
ANIM_SVG_URL="https://unpkg.com/lucide-static@latest/icons/loader-2.svg"
download_asset "$ANIM_SVG_URL" "$ANIM_DIR/spinner.svg" || true

cat > "$ANIM_DIR/motion.css" << 'EOF'
@keyframes orbDrift {
  0% { transform: translate(0, 0) scale(1); }
  100% { transform: translate(35px, -25px) scale(1.12); }
}
@keyframes floatAnim {
  0%, 100% { transform: translateY(0px); }
  50% { transform: translateY(-6px); }
}
@keyframes fadeSlideIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}
@keyframes pulseGlow {
  0%, 100% { filter: drop-shadow(0 0 6px rgba(99, 102, 241, 0.5)); }
  50% { filter: drop-shadow(0 0 16px rgba(34, 211, 238, 0.85)); }
}
.float-anim { animation: floatAnim 3.2s ease-in-out infinite; }
.pulse-glow { animation: pulseGlow 2.4s ease-in-out infinite; }
EOF

# 4. Install Desktop App Icon (branded gradient SVG)
cat > "$LOCAL_ICONS/auradrop.svg" << 'EOF'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="14" fill="#0d9488"/>
  <path d="M32 10L50 26L32 42L14 26Z" fill="none" stroke="#ffffff" stroke-width="4" stroke-linejoin="round"/><circle cx="32" cy="26" r="4.5" fill="#f59e0b"/><path d="M14 39L32 54L50 39" fill="none" stroke="#ffffff" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
EOF

# 5. Make launcher & server executable
chmod +x "$PROJECT_DIR/server.py" "$PROJECT_DIR/launch_app.sh" "$PROJECT_DIR/uninstall_linux.sh"

# 6. Install .desktop Application Entry
DESKTOP_FILE="$LOCAL_APPS/auradrop.desktop"
mkdir -p "$PIXMAPS_DIR"
cp "$LOCAL_ICONS/auradrop.svg" "$PIXMAPS_DIR/auradrop.svg"
cat > "$DESKTOP_FILE" << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=AuraDrop Pro
GenericName=Local File Sharing Hub
Comment=Fast local file, media & terminal hub across Wi-Fi
Exec=/bin/bash "$PROJECT_DIR/launch_app.sh"
Icon=$HOME/.local/share/icons/hicolor/128x128/apps/auradrop.png
Terminal=false
NoDisplay=false
Hidden=false
Categories=Network;FileTransfer;Utility;
StartupNotify=true
StartupWMClass=AuraDrop
EOF
command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true

chmod +x "$DESKTOP_FILE"
if [ -d "$HOME/Desktop" ]; then
  cp "$DESKTOP_FILE" "$HOME/Desktop/AuraDrop.desktop"
  chmod +x "$HOME/Desktop/AuraDrop.desktop"
  command -v gio >/dev/null 2>&1 && gio set "$HOME/Desktop/AuraDrop.desktop" metadata::trusted true 2>/dev/null || true
fi
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$LOCAL_APPS" 2>/dev/null || true

# 7. Optional systemd --user autostart
if [[ "${1:-}" == "--autostart" ]] && command -v systemctl >/dev/null 2>&1; then
  SYSTEMD_DIR="$HOME/.config/systemd/user"
  mkdir -p "$SYSTEMD_DIR"
  cat > "$SYSTEMD_DIR/auradrop.service" << EOF
[Unit]
Description=AuraDrop Local File Sharing Server
After=network.target

[Service]
ExecStart=/usr/bin/python3 $PROJECT_DIR/server.py --port $PORT
Restart=on-failure

[Install]
WantedBy=default.target
EOF
  systemctl --user daemon-reload
  systemctl --user enable --now auradrop.service
  echo "[+] Enabled systemd user service: auradrop.service"
fi

echo ""
echo "=========================================="
echo "  Setup Complete! AuraDrop is installed."
echo "  - App Menu: Search for 'AuraDrop'"
echo "  - Or run:   $PROJECT_DIR/launch_app.sh"
echo "=========================================="

if command -v g++ >/dev/null 2>&1 && [ -f "$PROJECT_DIR/native/fast_engine.cpp" ]; then
  g++ -O3 -shared -fPIC "$PROJECT_DIR/native/fast_engine.cpp" -o "$PROJECT_DIR/native/libaurafast.so" && echo "[+] Compiled C++17 native accelerator"
fi
