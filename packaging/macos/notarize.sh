#!/usr/bin/env bash
#
# Notarisiert das gebaute DMG bei Apple und heftet das Ticket an.
#
#   export APPLE_ID="du@example.com"
#   export APPLE_TEAM_ID="ABCDE12345"
#   export APPLE_APP_PASSWORD="xxxx-xxxx-xxxx-xxxx"   # App-spezifisches Passwort
#   ./packaging/macos/notarize.sh
#
# Ohne diesen Schritt zeigt macOS auf fremden Rechnern die Meldung
# "kann nicht geoeffnet werden, da der Entwickler nicht ueberprueft werden
# konnte" - auch wenn die App korrekt signiert ist.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DMG="${1:-$ROOT/dist/QuickOCR-1.0.0.dmg}"

for var in APPLE_ID APPLE_TEAM_ID APPLE_APP_PASSWORD; do
    if [[ -z "${!var:-}" ]]; then
        echo "FEHLER: \$$var ist nicht gesetzt" >&2
        exit 1
    fi
done

if [[ ! -f "$DMG" ]]; then
    echo "FEHLER: $DMG nicht gefunden - erst packaging/macos/build.sh ausfuehren" >&2
    exit 1
fi

echo "==> Hochladen und auf Freigabe warten (dauert typischerweise 2-15 Minuten)"
xcrun notarytool submit "$DMG" \
    --apple-id "$APPLE_ID" \
    --team-id "$APPLE_TEAM_ID" \
    --password "$APPLE_APP_PASSWORD" \
    --wait

echo "==> Ticket anheften"
# Danach funktioniert die Pruefung auch offline.
xcrun stapler staple "$DMG"

echo "==> Ergebnis pruefen"
xcrun stapler validate "$DMG"
spctl --assess --type open --context context:primary-signature -vv "$DMG"

echo
echo "Fertig: $DMG ist notarisiert und kann weitergegeben werden."
