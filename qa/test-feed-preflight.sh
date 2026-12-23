#!/bin/sh
# Real package-tool verification of signed feed and malformed input. Offline only.
set -eu
ROOT=$(cd "$(dirname "$0")/.." && pwd)
SDK="$1"
FEED="$2"
BRANCH="$3"
ARCH="$4"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
sed '/^main "\$@"$/d' "$ROOT/install.sh" > "$TMP/functions.sh"
. "$TMP/functions.sh"
BRANCH="$3"
ARCH="$4"
PKG_IS_APK=0
[ "$BRANCH" != 25.12 ] || PKG_IS_APK=1
SDK="$1"
FEED="$2"
fetch() {
 case "$1" in
   */keys/roamd-apk.rsa.pub) cp "$ROOT/keys/roamd-apk.rsa.pub" "$2" ;;
   */keys/roamd-usign.pub) cp "$ROOT/keys/roamd-usign.pub" "$2" ;;
   */packages.adb) cp "$FEED/packages.adb" "$2" ;;
   */Packages) cp "$FEED/Packages" "$2" ;;
   */Packages.sig) cp "$FEED/Packages.sig" "$2" ;;
   *) return 1 ;;
 esac
}
apk() { "$SDK/apk" "$@"; }
usign() { "$SDK/usign" "$@"; }
# command -v sees the shell function usign as available.
prepare_feed
[ -d "$STAGE" ] && rm -rf "$STAGE"
usign -V -m "$FEED/Packages" -p "$ROOT/keys/roamd-usign.pub" -x "$FEED/Packages.sig"
# Check exact full-file digests of the three packages, independent of native index.
python3 - "$FEED" "$BRANCH" "$(sed -n 's/^PKG_VERSION:=//p' "$ROOT/package/roamd/Makefile")" <<'PYTHON'
import hashlib,pathlib,sys
d=pathlib.Path(sys.argv[1]); fmt='apk' if sys.argv[2]=='25.12' else 'ipk'
records={}
for block in (d/'Packages').read_text().strip().split('\n\n'):
    fields=dict(line.split(': ',1) for line in block.splitlines() if ': ' in line and not line.startswith(' '))
    name=fields['Package']; filename=fields['Filename']
    assert name not in records and pathlib.Path(filename).name==filename and filename.endswith('.'+fmt)
    assert fields['Version']==sys.argv[3],fields
    assert hashlib.sha256((d/filename).read_bytes()).hexdigest()==fields['SHA256sum']
    records[name]=filename
assert set(records)=={'roamd','luci-app-roamd','luci-i18n-roamd-ru'}
assert set(records.values())=={x.name for x in d.glob('*.'+fmt)}
print('PASS: all three full-file SHA-256 digests in signed manifest')
PYTHON
cp "$FEED/Packages" "$TMP/bad"
printf '\nchanged\n' >> "$TMP/bad"
if usign -V -m "$TMP/bad" -p "$ROOT/keys/roamd-usign.pub" -x "$FEED/Packages.sig"; then
 echo "FAIL: modified manifest accepted"; exit 1
fi
fetch() { printf 'bad key\n' > "$2"; }
if prepare_feed; then echo 'FAIL: invalid key accepted'; exit 1; fi
rm -rf "$STAGE"
echo 'PASS: signed feed preflight and tamper rejection'
