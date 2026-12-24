#!/usr/bin/env python3
"""Native unit tests and static guards for imported roaming features."""
import pathlib, subprocess, tempfile
root=pathlib.Path(__file__).resolve().parents[1]
src=root/'package/roamd/src'
def func(file, name):
    s=(src/file).read_text()
    start=s.index(name)
    end=s.index('\n}',start)+2
    return s[start:end]
with tempfile.TemporaryDirectory() as d:
    p=pathlib.Path(d)
    subprocess.run(['cc','-std=gnu99','-Wall','-Wextra','-Werror',str(src/'tune.c'),str(src/'tune_test.c'),'-o',str(p/'tune')],check=True)
    subprocess.run([str(p/'tune')],check=True)
    code=r"""
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include <stddef.h>
enum roam_band {BAND_LOW,BAND_HIGH,BAND_6};
enum roam_lock {LOCK_NONE,LOCK_LOW,LOCK_HIGH,LOCK_6};
#define MESH_BAND_24 1
#define MESH_BAND_5 2
#define MESH_BAND_6 4
struct mesh_network {char encryption[32];char encryption_6[32];};
"""
    code+=func('bss.c','enum roam_band roam_band_from_freq(')+'\n'
    code+=func('config.c','static enum roam_lock opt_to_lock(')+'\n'
    code+=func('config.c','enum roam_band roam_locked_band(')+'\n'
    code+=func('mesh_networks.c','static const char *net_band_encryption(')+'\n'
    code+=r"""
int main(void) {
 assert(roam_band_from_freq(2412)==BAND_LOW);
 assert(roam_band_from_freq(5180)==BAND_HIGH);
 assert(roam_band_from_freq(5955)==BAND_6);
 assert(roam_band_from_freq(7115)==BAND_6);
 assert(roam_locked_band(opt_to_lock("6"))==BAND_6);
 assert(roam_locked_band(opt_to_lock("5"))==BAND_HIGH);
 assert(roam_locked_band(opt_to_lock("2"))==BAND_LOW);
 struct mesh_network n={.encryption="psk2"};
 assert(!net_band_encryption(&n,MESH_BAND_6));
 assert(!strcmp(net_band_encryption(&n,MESH_BAND_5),"psk2"));
 strcpy(n.encryption_6,"sae-mixed");
 assert(!strcmp(net_band_encryption(&n,MESH_BAND_6),"sae"));
 assert(!strcmp(net_band_encryption(&n,MESH_BAND_24),"psk2"));
 strcpy(n.encryption_6,"sae");
 assert(!strcmp(net_band_encryption(&n,MESH_BAND_6),"sae"));
 return 0;
}"""
    (p/'band.c').write_text(code)
    subprocess.run(['cc','-std=gnu99','-Wall','-Wextra','-Werror',str(p/'band.c'),'-o',str(p/'band')],check=True)
    subprocess.run([str(p/'band')],check=True)
assert '& 0x20' in func('bss.c','static bool client_rrm_beacon(')
assert '"mode", 1' in func('policy.c','static void beacon_req_send(')
deps=(src/'mesh_deps.c').read_text()
assert 'allow-untrusted' not in deps
assert deps.index('!pkg_download(apk, rollback, WPAD_STAGE_OLD)') < deps.index('pkg_cmd(apk ? "apk del"')
assert deps.index('apk verify') < deps.index('pkg_cmd(apk ? "apk del"')
assert 'if (changed && apply)' in (src/'tune_apply.c').read_text()
assert 'expected && !strcmp(expected, token)' in (src/'tune_apply.c').read_text()
print('PASS: 6 GHz classification/lock/encryption, tune algorithm, active Beacon Request and safety guards')
