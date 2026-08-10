#!/usr/bin/env bash
#
# Builds QuickOCR.app and QuickOCR.dmg.
#
#   ./packaging/macos/build.sh                    # build only (unsigned)
#   SIGN_IDENTITY="Developer ID Application: Name (TEAMID)" \
#     ./packaging/macos/build.sh                  # build and sign
#
# Notarize afterward with packaging/macos/notarize.sh.
#
# An unsigned .app runs on your own machine but gets blocked by Gatekeeper on
# other machines. For distribution, both signing *and* notarization are
# needed.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

APP="dist/QuickOCR.app"
DMG="dist/QuickOCR-1.0.0.dmg"
ENTITLEMENTS="packaging/macos/entitlements.plist"

PYTHON="${PYTHON:-python3}"
if [[ -x ".venv/bin/python" ]]; then
    PYTHON=".venv/bin/python"
fi

echo "==> Generating icons"
"$PYTHON" packaging/make_icons.py

echo "==> PyInstaller"
rm -rf build dist
"$PYTHON" -m PyInstaller packaging/quickocr.spec --noconfirm --distpath dist --workpath build

if [[ ! -d "$APP" ]]; then
    echo "ERROR: $APP was not created" >&2
    exit 1
fi

if [[ -n "${SIGN_IDENTITY:-}" ]]; then
    echo "==> Signing with: $SIGN_IDENTITY"
    # All bundled binaries first, then the bundle itself - this order is
    # mandatory, otherwise signing the outer bundle would invalidate a later
    # signature on something inside it.
    find "$APP" -type f \( -name "*.so" -o -name "*.dylib" \) -print0 |
        xargs -0 -I{} codesign --force --timestamp --options runtime \
            --entitlements "$ENTITLEMENTS" --sign "$SIGN_IDENTITY" {}

    codesign --force --deep --timestamp --options runtime \
        --entitlements "$ENTITLEMENTS" --sign "$SIGN_IDENTITY" "$APP"

    echo "==> Verifying signature"
    codesign --verify --deep --strict --verbose=2 "$APP"
else
    echo "==> Note: SIGN_IDENTITY not set - the .app remains unsigned."
fi

echo "==> Building DMG"
rm -f "$DMG"
STAGING="$(mktemp -d)"
cp -R "$APP" "$STAGING/"
ln -s /Applications "$STAGING/Applications"
hdiutil create -volname "QuickOCR" -srcfolder "$STAGING" -ov -format UDZO "$DMG"
rm -rf "$STAGING"

if [[ -n "${SIGN_IDENTITY:-}" ]]; then
    codesign --force --sign "$SIGN_IDENTITY" "$DMG"
fi

echo
echo "Done:"
echo "  $APP"
echo "  $DMG"
echo
echo "On first launch, macOS will ask for screen recording permission."
echo "QuickOCR then needs to be restarted once."
