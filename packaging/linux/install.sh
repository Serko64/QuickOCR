#!/usr/bin/env bash
#
# Installiert QuickOCR fuer den aktuellen Benutzer (keine Root-Rechte noetig).
# Wird aus dem entpackten Release-Tarball heraus ausgefuehrt:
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

echo "==> Installiere nach $PREFIX"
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
echo "Fertig. QuickOCR steht im Anwendungsmenue und laesst sich mit"
echo "  $BIN_DIR/QuickOCR"
echo "starten. Falls '$BIN_DIR' nicht in PATH steht, dem PATH in der Shell-"
echo "Konfiguration hinzufuegen."
echo
echo "Hinweis: QuickOCR braucht eine X11-Sitzung (kein reines Wayland) fuer"
echo "globale Tastenkuerzel und Bildschirmaufnahme."
