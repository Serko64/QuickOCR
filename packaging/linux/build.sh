#!/usr/bin/env bash
#
# Baut QuickOCR fuer Linux (X11).
#
#   ./packaging/linux/build.sh
#
# Ergebnis:
#   dist/QuickOCR/                              (Programmverzeichnis)
#   dist/QuickOCR-1.0.0-linux-x86_64.tar.gz      (Release-Archiv mit install.sh)
#   dist/QuickOCR-1.0.0-x86_64.AppImage          (nur falls appimagetool gefunden wird)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

VERSION="1.0.0"
ARCH="$(uname -m)"
PYTHON="${PYTHON:-python3}"
if [[ -x ".venv/bin/python" ]]; then
    PYTHON=".venv/bin/python"
fi

echo "==> Icons erzeugen"
"$PYTHON" packaging/make_icons.py

echo "==> PyInstaller"
rm -rf build dist
"$PYTHON" -m PyInstaller packaging/quickocr.spec --noconfirm --distpath dist --workpath build

if [[ ! -d dist/QuickOCR ]]; then
    echo "FEHLER: dist/QuickOCR wurde nicht erzeugt" >&2
    exit 1
fi

echo "==> Release-Archiv bauen"
STAGE="dist/QuickOCR-${VERSION}-linux-${ARCH}"
rm -rf "$STAGE"
mkdir -p "$STAGE"
cp -R dist/QuickOCR "$STAGE/"
cp packaging/linux/quickocr.desktop "$STAGE/"
cp packaging/linux/install.sh "$STAGE/"
chmod +x "$STAGE/install.sh"
if [[ -f assets/icons/png/quickocr-256.png ]]; then
    cp assets/icons/png/quickocr-256.png "$STAGE/quickocr.png"
fi

tar czf "dist/QuickOCR-${VERSION}-linux-${ARCH}.tar.gz" -C dist "QuickOCR-${VERSION}-linux-${ARCH}"
rm -rf "$STAGE"
echo "    dist/QuickOCR-${VERSION}-linux-${ARCH}.tar.gz"

echo "==> AppImage"
if command -v appimagetool >/dev/null 2>&1; then
    APPDIR="dist/QuickOCR.AppDir"
    rm -rf "$APPDIR"
    mkdir -p "$APPDIR/usr/bin" "$APPDIR/usr/share/applications" \
             "$APPDIR/usr/share/icons/hicolor/256x256/apps"

    cp -R dist/QuickOCR/. "$APPDIR/usr/bin/"
    sed "s|^Exec=.*|Exec=QuickOCR|" packaging/linux/quickocr.desktop \
        > "$APPDIR/usr/share/applications/quickocr.desktop"
    cp "$APPDIR/usr/share/applications/quickocr.desktop" "$APPDIR/quickocr.desktop"

    if [[ -f assets/icons/png/quickocr-256.png ]]; then
        cp assets/icons/png/quickocr-256.png \
           "$APPDIR/usr/share/icons/hicolor/256x256/apps/quickocr.png"
        cp assets/icons/png/quickocr-256.png "$APPDIR/quickocr.png"
    fi

    cat > "$APPDIR/AppRun" <<'EOF'
#!/usr/bin/env bash
HERE="$(dirname "$(readlink -f "${0}")")"
exec "$HERE/usr/bin/QuickOCR" "$@"
EOF
    chmod +x "$APPDIR/AppRun"

    ( cd dist && ARCH="$ARCH" appimagetool "QuickOCR.AppDir" \
        "QuickOCR-${VERSION}-${ARCH}.AppImage" )
    rm -rf "$APPDIR"
    echo "    dist/QuickOCR-${VERSION}-${ARCH}.AppImage"
else
    echo "    appimagetool nicht gefunden - uebersprungen."
    echo "    https://github.com/AppImage/AppImageKit/releases fuer eine AppImage."
fi

echo
echo "Fertig. Installation beim Nutzer mit:"
echo "  tar xzf QuickOCR-${VERSION}-linux-${ARCH}.tar.gz"
echo "  cd QuickOCR-${VERSION}-linux-${ARCH} && ./install.sh"
echo
echo "Hinweis: QuickOCR braucht eine X11-Sitzung (kein reines Wayland) fuer"
echo "globale Tastenkuerzel und Bildschirmaufnahme."
