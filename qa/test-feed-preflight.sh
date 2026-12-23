#!/bin/sh
# Run against the signed QA feed; no router files or package manager settings touched.
set -eu
ROOT=$(cd "$(dirname "$0")/.." && pwd)
APK="$1"
FEED="$2"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
sed '/^main "\$@"$/d' "$ROOT/install.sh" > "$TMP/functions.sh"
. "$TMP/functions.sh"
PKG_IS_APK=1
BRANCH=25.12
ARCH=aarch64_cortex-a53
fetch() {
 case "$1" in
   */keys/roamd-apk.rsa.pub) cp "$ROOT/keys/roamd-apk.rsa.pub" "$2" ;;
   */packages.adb) cp "$FEED/packages.adb" "$2" ;;
   *) return 1 ;;
 esac
}
apk() { "$APK" "$@"; }
prepare_feed
[ -d "$STAGE" ] && rm -rf "$STAGE"
# Wrong key hash must be rejected before attempting index verification.
fetch() { printf 'bad key\n' > "$2"; }
if prepare_feed; then echo 'FAIL: invalid key accepted'; exit 1; fi
rm -rf "$STAGE"
echo 'PASS: signed feed preflight accepts verified index and rejects wrong key'
