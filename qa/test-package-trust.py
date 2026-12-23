#!/usr/bin/env python3
"""Package fetching must fail closed on missing trust and refused redirects."""
import pathlib
import subprocess
import tempfile

ROOT=pathlib.Path(__file__).resolve().parents[1]
SRC=(ROOT/'package/roamd/src/mesh_pkg.c').read_text()

def function(sig):
    start=SRC.index(sig+'\n{')
    return SRC[start:SRC.index('\n}',start)+2]

code=r'''
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define R_OK 4
#define SYS_CERTS "system.crt"
#define PKG_CERT "pinned.crt"
#define ROAM_L_ERR 0
#define PKG_TIMEOUT 100
struct uclient { void *priv; };
struct ops { int (*context_add_ca_crt_file)(void *,const char *); };
struct pkg_fetch { struct { void (*cb)(void); } finish; FILE *out; void *ssl; const struct ops *ops; struct uclient *cl; void (*cb)(void); void *priv; bool ok, failed; };
typedef void (*mesh_pkg_cb)(void);
static int system_ca, pinned_ca, connections, cleanups, validations, scheduled;
static int access(const char *p,int mode){(void)mode;return (!strcmp(p,SYS_CERTS)?system_ca:pinned_ca)==0?-1:0;}
static int addca(void *c,const char *p){(void)c;return (!strcmp(p,SYS_CERTS)?system_ca:pinned_ca)==1?0:-1;}
static const struct ops trust={addca};
static void *mesh_ssl_context(const struct ops **o){*o=&trust;return (void*)&trust;}
static void finish_cb(void){}
static void uloop_timeout_set(void *t,int d){(void)t;(void)d;scheduled++;}
static void roam_log(int level,const char *m){(void)level;(void)m;}
static struct uclient client;
static int fetch_cb;
static struct uclient *uclient_new(const char *u,void *a,const int *b){(void)u;(void)a;(void)b;return &client;}
static void uclient_http_set_ssl_ctx(struct uclient *c,const struct ops *o,void *ssl,bool verify){(void)c;(void)o;(void)ssl;assert(verify);validations++;}
static void uclient_set_timeout(struct uclient *c,int t){(void)c;(void)t;}
static int uclient_connect(struct uclient *c){(void)c;connections++;return 0;}
static int uclient_http_set_request_type(struct uclient *c,const char *t){(void)c;(void)t;return 0;}
static int uclient_request(struct uclient *c){(void)c;return 0;}
static void fetch_free(struct pkg_fetch *f){if(f->out)fclose(f->out);free(f);cleanups++;}
'''+ '\n'.join(function(x) for x in ['static bool pkg_redirect_ok(const char *location)','static void fetch_done(struct pkg_fetch *f, bool ok)','static bool fetch_add_ca(struct pkg_fetch *f, const char *path)','bool mesh_pkg_get(const char *url, const char *path, mesh_pkg_cb cb, void *priv)'])+ r'''
int main(void){
    assert(!pkg_redirect_ok(NULL)); assert(!pkg_redirect_ok(""));
    assert(pkg_redirect_ok("https://example.test/a"));assert(pkg_redirect_ok("/feed/Packages"));assert(pkg_redirect_ok("Packages"));
    assert(!pkg_redirect_ok("http://example.test/a"));assert(!pkg_redirect_ok("ftp://example.test/a"));assert(!pkg_redirect_ok("HTTP://example.test/a"));
    assert(!mesh_pkg_get("http://example.test/a",NULL,NULL,NULL));assert(connections==0);
    for(system_ca=0;system_ca<3;system_ca++)for(pinned_ca=0;pinned_ca<3;pinned_ca++){
        connections=validations=0;
        bool valid=system_ca==1||pinned_ca==1;
        assert(mesh_pkg_get("https://example.test/a",NULL,NULL,NULL)==valid);
        assert(connections==valid&&validations==valid);
        if(valid)fetch_free(client.priv);
    }
    struct pkg_fetch f={0};fetch_done(&f,false);fetch_done(&f,true);assert(f.failed&&!f.ok&&scheduled==2);
    puts("PASS: trust matrix (absent/valid/invalid CA), HTTPS redirects and sticky download failure");
}
'''
with tempfile.TemporaryDirectory() as d:
    d=pathlib.Path(d);(d/'test.c').write_text(code)
    subprocess.run(['cc','-std=gnu99','-Wall','-Wextra','-Werror',str(d/'test.c'),'-o',str(d/'test')],check=True)
    subprocess.run([str(d/'test')],check=True)
