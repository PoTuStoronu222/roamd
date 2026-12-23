#!/usr/bin/env python3
"""Exercise the actual manifest parser and pin the update trust paths."""
import pathlib, subprocess, tempfile
root=pathlib.Path(__file__).resolve().parents[1]
src=(root/'package/roamd/src/mesh_pkg.c').read_text()
start=src.index('static bool opkg_meta(')
parser=src[start:src.index('\n}',start)+2]
code=r'''
#include <stdio.h>
#include <stdbool.h>
#include <assert.h>
#include <string.h>
struct mesh_pkg_meta { char file[64]; char sum[65]; char version[36]; bool adb; };
'''+parser+r'''
static bool check(const char *file, const char *version, const char *hash) {
 char text[512]; struct mesh_pkg_meta m;
 snprintf(text,sizeof text,"Package: roamd\nVersion: %s\nFilename: %s\nSHA256sum: %s\n\n",version,file,hash);
 return opkg_meta(text,"roamd",&m);
}
int main(void) {
 const char *sum="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
 assert(check("roamd-1.3.2-r1.apk","1.3.2-r1",sum));
 assert(check("roamd_1.3.2-r1_mipsel_24kc.ipk","1.3.2-r1",sum));
 assert(!check("../roamd.apk","1.3.2-r1",sum));
 assert(!check("roamd';bad.apk","1.3.2-r1",sum));
 assert(!check("evil.apk","1.3.2-r1",sum));
 assert(!check("roamd.apk.txt","1.3.2-r1",sum));
 assert(!check("r","1.3.2-r1",sum));
 assert(!check("roamd-1.apk","",sum));
 assert(!check("roamd-1.apk","1.3.2-r1","aa"));
 puts("PASS: manifest parser rejects path injection, malformed hashes and wrong package names");
}
'''
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d);(p/'t.c').write_text(code)
 subprocess.run(['cc','-std=gnu99','-Wall','-Wextra','-Werror',str(p/'t.c'),'-o',str(p/'t')],check=True)
 subprocess.run([str(p/'t')],check=True)
assert '"/usr/bin/usign", "-V"' in src and 'ROAMD_MANIFEST_KEY' in src
assert 'Packages.sig' in src and 'apk_index_meta(' not in src
assert 'roam_sha256_file(path, hex' in src
assert 'pkg_run %s install roamd' not in (root/'package/roamd/src/mesh_node_pkg.c').read_text()
assert (root/'package/roamd/files/signing.pub').read_bytes()==(root/'keys/roamd-usign.pub').read_bytes()
assert (root/'package/roamd/files/signing.rsa.pub').read_bytes()==(root/'keys/roamd-apk.rsa.pub').read_bytes()
assert 'https://ground-zerro.github.io/roamd/feed-%b-%a' in (root/'package/roamd/src/mesh.c').read_text()
print("PASS: signed manifest is required for automatic updates, no upstream fallback, bundled keys match")
