#!/usr/bin/env bash
#
# Installs QuickOCR for the current user (no root rights needed).
# Run from inside the extracted release tarball:
#
#   tar xzf QuickOCR-1.0.0-linux-x86_64.tar.gz
#   cd QuickOCR-1.0.0-linux-x86_64
#   ./install.sh
#
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

PREFIX="${XDG_DATA_HOME:-$HOME/.local/share}/quickocr"
BIN_DIR="${HOME}/.local/bin"
APPS_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/256x256/apps"

echo "==> Installing to $PREFIX"
mkdir -p "$PREFIX" "$BIN_DIR" "$APPS_DIR" "$ICON_DIR"
rm -rf "$PREFIX"/*
cp -R "$HERE/QuickOCR/." "$PREFIX/"

ln -sf "$PREFIX/QuickOCR" "$BIN_DIR/QuickOCR"

if [[ -f "$PREFIX/assets/icons/quickocr-256.png" ]]; then
    cp "$PREFIX/assets/icons/quickocr-256.png" "$ICON_DIR/quickocr.png"
elif [[ -f "$HERE/quickocr.png" ]]; then
    cp "$HERE/quickocr.png" "$ICON_DIR/quickocr.png"
fi

sed "s|^Exec=.*|Exec=$BIN_DIR/QuickOCR|" "$HERE/quickocr.desktop" > "$APPS_DIR/quickocr.desktop"

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
fi

echo
echo "Done. QuickOCR is in the application menu and can be started with"
echo "  $BIN_DIR/QuickOCR"
echo "If '$BIN_DIR' isn't on PATH, add it in your shell configuration."
echo
echo "Note: QuickOCR needs an X11 session (not pure Wayland) for global"
echo "keyboard shortcuts and screen capture."
