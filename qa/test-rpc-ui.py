#!/usr/bin/env python3
"""Fault-injection for failed RPC startup and theme-neutral Mesh instructions."""
import pathlib
import re
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
RPC = ROOT / 'package/roamd/src/mesh_rpc.c'
UI = ROOT / 'package/luci-app-roamd/htdocs/luci-static/resources/view/roamd/mesh.js'


def test_rpc():
    src = RPC.read_text()
    start = src.index('static bool req_start(struct rpc_req *r)\n{')
    code = src[start:src.index('\n}', start) + 2]
    harness = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define MESH_ADDR_MAX 64
#define MEMBERS_CERT "/tmp/%s.crt"
#define RPC_BODY_MAX 1024
#define RPC_TIMEOUT 12000
#define R_OK 4
static int stage, drops, cancels;
struct uclient { void *priv; };
struct ssl_ops { int (*context_add_ca_crt_file)(void *, const char *); };
struct rpc_req { int finish; bool ok,login; struct uclient *cl; void *ssl; const struct ssl_ops *ops; char id[16],addr[64]; };
static int cert_add(void *ssl, const char *cert) {(void)ssl;(void)cert;return stage==8?-1:0;}
static const struct ssl_ops ops = {cert_add};
static struct uclient client;
static int rpc_cb;
static void conn_drop(struct rpc_req *r) {if(r->cl||r->ssl) drops++; r->cl=NULL; r->ssl=NULL;}
static void uloop_timeout_cancel(int *t) {(void)t; cancels++;}
static const char *session_get(const char *id) {(void)id; return "sid";}
static bool body_build(struct rpc_req *r,char *body,size_t n) {(void)r; snprintf(body,n,"{}"); return stage!=1;}
static int access(const char *p,int mode) {(void)p;(void)mode;return stage==2?-1:0;}
static void url_of(const char *addr,char *out,size_t len) {snprintf(out,len,"https://%s/ubus",addr);}
static void *mesh_ssl_context(const struct ssl_ops **o) {*o=&ops;return stage==3?NULL:(void*)&ops;}
static struct uclient *uclient_new(const char *url,void *a,const int *b) {(void)url;(void)a;(void)b;return stage==4?NULL:&client;}
static void uclient_http_set_ssl_ctx(struct uclient *c,const struct ssl_ops *o,void *ssl,bool v) {(void)c;(void)o;(void)ssl;(void)v;}
static void uclient_set_timeout(struct uclient *c,int t) {(void)c;(void)t;}
static int uclient_connect(struct uclient *c) {(void)c;return stage==5?-1:0;}
static int uclient_http_set_request_type(struct uclient *c,const char *t) {(void)c;(void)t;return stage==6?-1:0;}
static void uclient_http_reset_headers(struct uclient *c){(void)c;}
static void uclient_http_set_header(struct uclient *c,const char *k,const char *v){(void)c;(void)k;(void)v;}
static void uclient_write(struct uclient *c,const char *b,size_t n){(void)c;(void)b;(void)n;}
static int uclient_request(struct uclient *c){(void)c;return stage==7?-1:0;}
'''
    cases = r'''
int main(void) {
    for (stage=1; stage<=8; stage++) {
        struct rpc_req r={.ok=true,.id="node",.addr="192.0.2.1"};
        cancels=drops=0;
        assert(!req_start(&r));
        assert(!r.ok && !r.cl && !r.ssl && cancels==1);
        assert(drops==(stage>=4));
    }
    stage=0; cancels=drops=0;
    struct rpc_req r={.ok=true,.id="node",.addr="192.0.2.1"};
    assert(req_start(&r)); assert(r.cl && r.ssl && !r.ok && !cancels && !drops);
    conn_drop(&r);
    puts("PASS: eight failed RPC stages release resources; success remains live");
}
'''
    with tempfile.TemporaryDirectory() as d:
        d=pathlib.Path(d)
        (d/'rpc.c').write_text(harness+code+cases)
        subprocess.run(['cc','-std=gnu99','-Wall','-Wextra','-Werror',str(d/'rpc.c'),'-o',str(d/'rpc')],check=True)
        subprocess.run([str(d/'rpc')],check=True)


def test_ui():
    src=UI.read_text()
    intro=src[src.index('function renderNodes(state) {'):src.index('\n\tvar deps =',src.index('function renderNodes(state) {'))]
    assert 'background:transparent;color:inherit' in intro
    assert 'border:1px solid currentColor' in intro
    assert re.search(r"E\('strong', \{\},\s*_\('Connect a LAN port",intro)
    assert 'background:#' not in intro and 'color:#' not in intro
    subprocess.run(['node','--check',str(UI)],check=True)
    print('PASS: Mesh enrollment note inherits foreground and background (static UI regression)')

if __name__=='__main__':
    test_rpc()
    test_ui()
