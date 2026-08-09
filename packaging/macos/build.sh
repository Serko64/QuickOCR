#!/usr/bin/env bash
#
# Baut QuickOCR.app und QuickOCR.dmg.
#
#   ./packaging/macos/build.sh                    # nur bauen (unsigniert)
#   SIGN_IDENTITY="Developer ID Application: Name (TEAMID)" \
#     ./packaging/macos/build.sh                  # bauen und signieren
#
# Notarisierung danach mit packaging/macos/notarize.sh.
#
# Eine unsignierte .app laeuft auf dem eigenen Rechner, wird auf fremden aber
# von Gatekeeper blockiert. Fuer die Weitergabe sind Signatur *und*
# Notarisierung noetig.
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

echo "==> Icons erzeugen"
"$PYTHON" packaging/make_icons.py

echo "==> PyInstaller"
rm -rf build dist
"$PYTHON" -m PyInstaller packaging/quickocr.spec --noconfirm --distpath dist --workpath build

if [[ ! -d "$APP" ]]; then
    echo "FEHLER: $APP wurde nicht erzeugt" >&2
    exit 1
fi

if [[ -n "${SIGN_IDENTITY:-}" ]]; then
    echo "==> Signieren mit: $SIGN_IDENTITY"
    # Erst alle mitgelieferten Binaries, dann das Bundle selbst - die Reihenfolge
    # ist zwingend, eine Signatur aussen wird sonst durch spaeteres Signieren
    # innen wieder ungueltig.
    find "$APP" -type f \( -name "*.so" -o -name "*.dylib" \) -print0 |
        xargs -0 -I{} codesign --force --timestamp --options runtime \
            --entitlements "$ENTITLEMENTS" --sign "$SIGN_IDENTITY" {}

    codesign --force --deep --timestamp --options runtime \
        --entitlements "$ENTITLEMENTS" --sign "$SIGN_IDENTITY" "$APP"

    echo "==> Signatur pruefen"
    codesign --verify --deep --strict --verbose=2 "$APP"
else
    echo "==> Hinweis: kein SIGN_IDENTITY gesetzt - die .app bleibt unsigniert."
fi

echo "==> DMG bauen"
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
echo "Fertig:"
echo "  $APP"
echo "  $DMG"
echo
echo "Beim ersten Start fragt macOS nach der Berechtigung zur Bildschirmaufnahme."
echo "Danach muss QuickOCR einmal neu gestartet werden."
