#!/usr/bin/env python3
"""Compile the actual public-key transfer routine with fault injection."""
import pathlib, subprocess, tempfile
root=pathlib.Path(__file__).resolve().parents[1]
source=(root/'package/roamd/src/mesh_node_pkg.c').read_text()
assert 'apk add --allow-untrusted' not in source
assert 'apk add --allow-untrusted' not in (root/'package/roamd/src/mesh_update.c').read_text()
start=source.index('static bool node_apk_key(const char *addr)\n{')
fn=source[start:source.index('\n}',start)+2]
harness=r'''
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#define R_OK 4
#define ROAMD_APK_KEY "/etc/apk/keys/roamd-potustoronu.rsa.pub"
#define ROAMD_APK_PUBLIC "/usr/share/roamd/signing.rsa.pub"
#define NODE_SSH_SHORT 15000
static int stage, copied, commands;
static int access(const char *p,int mode){(void)p;(void)mode;return stage==1?-1:0;}
static bool roam_sha256_file(const char *p,char *sum,size_t len){assert(!strcmp(p,ROAMD_APK_PUBLIC));memset(sum,'a',len-1);sum[len-1]=0;return stage!=2;}
static bool mesh_scp(const char *p,const char *a,const char *tmp){(void)a;assert(!strcmp(p,ROAMD_APK_PUBLIC)&&!strcmp(tmp,"/tmp/roamd-fork-signing.pub"));copied++;return stage!=3;}
static int mesh_ssh(const char *a,const char *cmd,void *buf,int len,int timeout){(void)a;(void)buf;(void)len;(void)timeout;commands++;assert(strstr(cmd,"sha256sum -c")&&strstr(cmd,"cmp -s")&&strstr(cmd,ROAMD_APK_KEY)&&strstr(cmd,"chmod 644")&&!strstr(cmd,"allow-untrusted"));return stage==4?1:0;}
'''+fn+r'''
int main(void){
  for(stage=0;stage<=4;stage++){
    copied=commands=0;
    assert(node_apk_key("192.0.2.1")== (stage==0));
    assert(copied==(stage==0||stage>=3));
    assert(commands==(stage==0||stage==4));
  }
  puts("PASS: public key transfer, hash and SSH failures; APK trust bypass absent");
}
'''
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d);(p/'test.c').write_text(harness)
 subprocess.run(['cc','-std=gnu99','-Wall','-Wextra','-Werror','-o',str(p/'test'),str(p/'test.c')],check=True)
 subprocess.run([str(p/'test')],check=True)
