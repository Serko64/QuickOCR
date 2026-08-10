#!/usr/bin/env bash
#
# Builds QuickOCR for Linux (X11).
#
#   ./packaging/linux/build.sh
#
# Result:
#   dist/QuickOCR/                              (program directory)
#   dist/QuickOCR-1.0.0-linux-x86_64.tar.gz      (release archive with install.sh)
#   dist/QuickOCR-1.0.0-x86_64.AppImage          (only if appimagetool is found)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

VERSION="1.0.0"
ARCH="$(uname -m)"
PYTHON="${PYTHON:-python3}"
if [[ -x ".venv/bin/python" ]]; then
    PYTHON=".venv/bin/python"
fi

echo "==> Generating icons"
"$PYTHON" packaging/make_icons.py

echo "==> PyInstaller"
rm -rf build dist
"$PYTHON" -m PyInstaller packaging/quickocr.spec --noconfirm --distpath dist --workpath build

if [[ ! -d dist/QuickOCR ]]; then
    echo "ERROR: dist/QuickOCR was not created" >&2
    exit 1
fi

echo "==> Building release archive"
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
    echo "    appimagetool not found - skipped."
    echo "    Get one from https://github.com/AppImage/AppImageKit/releases for an AppImage."
fi

echo
echo "Done. Install for the user with:"
echo "  tar xzf QuickOCR-${VERSION}-linux-${ARCH}.tar.gz"
echo "  cd QuickOCR-${VERSION}-linux-${ARCH} && ./install.sh"
echo
echo "Note: QuickOCR needs an X11 session (not pure Wayland) for global"
echo "keyboard shortcuts and screen capture."
