#!/usr/bin/env python3
"""Host-side regression tests for enrollment SAN and release/architecture parsing."""
import pathlib
import re
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / 'package/roamd/src'


def function(file, name):
    text = (SRC / file).read_text()
    start = re.search(r'^(?:static )?\w+\s+' + name + r'\([^\n]*\)\n\{', text, re.M)
    assert start, name
    end = text.index('\n}', start.end()) + 2
    return text[start.start():end]


def run():
    header = (SRC / 'mesh.h').read_text()
    arch_max = re.search(r'^#define MESH_ARCH_MAX\s+(\d+)', header, re.M).group(1)
    arches = sorted({line.split()[0] for p in (ROOT / 'targets').glob('*.txt') if p.name != 'branches.txt' for line in p.read_text().splitlines() if line.strip()})
    cases = '\n'.join('    good("%s");' % a for a in arches)
    code = '''#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define MESH_ARCH_MAX ''' + arch_max + '''
#define MESH_URL_MAX 192
struct { char pkg_url[MESH_URL_MAX]; } mesh;
''' + '\n'.join(function(f, n) for f,n in [('mesh.c','mesh_unquote'),('mesh_update.c','mesh_os_branch'),('mesh_update.c','mesh_release_parse'),('mesh_pkg.c','pkg_url'),('mesh_pkg.c','mesh_pkg_feed_url')]) + '''
static void good(const char *want) {
    char data[256], branch[12], arch[MESH_ARCH_MAX], url[256], expected[256];
    snprintf(data, sizeof data, "DISTRIB_RELEASE='25.12.7'\\nDISTRIB_ARCH='%s'\\n", want);
    assert(mesh_release_parse(data, branch, sizeof branch, arch, sizeof arch));
    assert(!strcmp(branch,"25.12"));
    if(strcmp(arch,want)) { fprintf(stderr,"truncation: %s vs %s\\n",arch,want); abort(); }
    strcpy(mesh.pkg_url,"https://example.test/roamd/feed-%b-%a");
    assert(mesh_pkg_feed_url(branch, arch, url, sizeof url));
    snprintf(expected, sizeof expected,"https://example.test/roamd/feed-25.12-%s",want);
    assert(!strcmp(url,expected));
}
int main(void) {
''' + cases + '''
    char data[]="DISTRIB_RELEASE='25.12.7'\\nDISTRIB_ARCH='arm_cortex-a7_neon-vfpv4'\\n", branch[12], small[24], url[16];
    assert(!mesh_release_parse(data,branch,sizeof branch,small,sizeof small));
    char bad[]="DISTRIB_RELEASE='25.12.7'\\nDISTRIB_ARCH='../etc'\\n";
    assert(!mesh_release_parse(bad,branch,sizeof branch,small,sizeof small));
    char invalid[]="DISTRIB_RELEASE='SNAPSHOT'\\nDISTRIB_ARCH='aarch64_cortex-a53'\\n";
    assert(!mesh_release_parse(invalid,branch,sizeof branch,small,sizeof small));
    assert(!mesh_os_branch("25.12.7",branch,3));
    assert(!mesh_pkg_feed_url("25.12","aarch64_cortex-a53",url,sizeof url));
    strcpy(mesh.pkg_url,"https://example.test/roamd");
    assert(!mesh_pkg_feed_url("25.12","aarch64_cortex-a53",url,sizeof url));
    puts("architecture/release/feed URL regression OK");
}
'''
    # pkg_url is static; include its declaration as in production.
    code = code.replace('\nbool pkg_url(', '\nstatic bool pkg_url(')
    cert_source = (SRC / 'mesh_acquire.c').read_text()
    assert 'subjectAltName=IP:%s' in cert_source and 'subjectAltName=DNS:%s' not in cert_source, 'node certificate must have IP SAN'
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d/'test.c').write_text(code)
        subprocess.run(['cc','-std=gnu99','-Wall','-Wextra','-Werror','-o',str(d/'test'),str(d/'test.c')],check=True)
        subprocess.run([str(d/'test')],check=True)
        # Reproduce the difference in certificate semantics independently of router hardware.
        for san, expected_ok in [('DNS:192.0.2.101', False), ('IP:192.0.2.101', True)]:
            subprocess.run(['openssl','req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:prime256v1','-nodes','-days','1','-subj','/CN=192.0.2.101','-addext','subjectAltName='+san,'-keyout',str(d/'key.pem'),'-out',str(d/'cert.pem')], check=True, stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            result=subprocess.run(['openssl','verify','-CAfile',str(d/'cert.pem'),'-verify_ip','192.0.2.101',str(d/'cert.pem')], capture_output=True)
            assert (result.returncode==0)==expected_ok, result.stderr
        print('DNS SAN rejected; IP SAN accepted')
    print(f'PASS: {len(arches)} architecture identifiers + malformed/undersized cases and TLS SAN')

if __name__ == '__main__':
    run()
