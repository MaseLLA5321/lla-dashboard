#!/usr/bin/env bash
# Rebuild and encrypt the dashboard page into this repo's index.html.
# Usage: STATICRYPT_PASSWORD=... build/publish.sh <dashboard index.html fragment> <data dir>
# Needs node and staticrypt@3 (npm i -g staticrypt@3 or a local install on PATH). Never commit the data dir.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$1"; DATA="$2"; TMP="$(mktemp -d)"
: "${STATICRYPT_PASSWORD:?set STATICRYPT_PASSWORD}"
node "$REPO/build/build.mjs" "$SRC" "$DATA" "$TMP/plain/index.html"
cd "$REPO"
staticrypt "$TMP/plain/index.html" -c .staticrypt.json -t build/password_template.html -d "$TMP/enc" --remember 90 \
  --template-title "LLA Stats" --template-instructions "Enter your password to open the dashboard." --template-button "Open" \
  --template-placeholder "Password" --template-color-primary "#1c2d48" --template-color-secondary "#0f1b2d" --template-error "Wrong password"
cp "$TMP/enc/index.html" "$REPO/index.html"
rm -rf "$TMP"
echo "index.html updated (encrypted)"
