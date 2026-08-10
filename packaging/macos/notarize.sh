#!/usr/bin/env bash
#
# Notarizes the built DMG with Apple and staples the ticket to it.
#
#   export APPLE_ID="you@example.com"
#   export APPLE_TEAM_ID="ABCDE12345"
#   export APPLE_APP_PASSWORD="xxxx-xxxx-xxxx-xxxx"   # app-specific password
#   ./packaging/macos/notarize.sh
#
# Without this step, macOS shows "can't be opened because the developer
# cannot be verified" on other machines - even if the app is correctly
# signed.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DMG="${1:-$ROOT/dist/QuickOCR-1.0.0.dmg}"

for var in APPLE_ID APPLE_TEAM_ID APPLE_APP_PASSWORD; do
    if [[ -z "${!var:-}" ]]; then
        echo "ERROR: \$$var is not set" >&2
        exit 1
    fi
done

if [[ ! -f "$DMG" ]]; then
    echo "ERROR: $DMG not found - run packaging/macos/build.sh first" >&2
    exit 1
fi

echo "==> Uploading and waiting for approval (typically 2-15 minutes)"
xcrun notarytool submit "$DMG" \
    --apple-id "$APPLE_ID" \
    --team-id "$APPLE_TEAM_ID" \
    --password "$APPLE_APP_PASSWORD" \
    --wait

echo "==> Stapling the ticket"
# After this, verification also works offline.
xcrun stapler staple "$DMG"

echo "==> Verifying the result"
xcrun stapler validate "$DMG"
spctl --assess --type open --context context:primary-signature -vv "$DMG"

echo
echo "Done: $DMG is notarized and ready to distribute."
