#!/usr/bin/env bash
set -euo pipefail

rm -f "$HOME/.local/share/applications/auradrop.desktop"
rm -f "$HOME/Desktop/AuraDrop.desktop"
rm -f "$HOME/.local/share/icons/hicolor/scalable/apps/auradrop.svg"

if command -v systemctl >/dev/null 2>&1 && [ -f "$HOME/.config/systemd/user/auradrop.service" ]; then
  systemctl --user disable --now auradrop.service 2>/dev/null || true
  rm -f "$HOME/.config/systemd/user/auradrop.service"
  systemctl --user daemon-reload 2>/dev/null || true
fi

if [ -f "/tmp/auradrop_linux.pid" ]; then
  kill "$(cat /tmp/auradrop_linux.pid)" 2>/dev/null || true
  rm -f /tmp/auradrop_linux.pid
fi

echo "AuraDrop desktop integration removed."
