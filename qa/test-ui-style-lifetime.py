#!/usr/bin/env python3
"""CSS belongs to each LuCI view, not a shared head element (SPA-safe)."""
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
VIEW = ROOT / 'package/luci-app-roamd/htdocs/luci-static/resources/view/roamd'


def main():
    mesh = (VIEW / 'mesh.js').read_text(encoding='utf-8')
    roaming = (VIEW / 'roamd.js').read_text(encoding='utf-8')
    common = (VIEW / 'common.js').read_text(encoding='utf-8')
    # Both routes, including read-only Mesh nodes, must own a distinct link.
    assert 'common.ensureStyle()' not in mesh + roaming
    assert 'id\': \'roamd-style\'' not in common
    assert 'document.querySelector(\'head\')' not in common
    assert 'common.styleLink(), E(\'h2\', {}, _(\'Mesh Wi-Fi system\'))' in mesh
    assert 'node.insertBefore(common.styleLink(), node.firstChild)' in roaming
    assert '[ common.styleLink(), common.controlBanner(meshState), form ]' in roaming
    # No global DOM is required to make a new link for every render.
    js = r"""
const fs = require('fs'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
const baseclass = { extend: x => x }, rpc = { declare: () => () => {} };
const E = (tag, attrs) => ({ tag, attrs });
const L = { resource: path => '/luci-static/resources/' + path };
const api = new Function('baseclass', 'rpc', 'uci', 'ui', 'L', 'E', '_', source)
    (baseclass, rpc, {}, {}, L, E, x => x);
const links = Array.from({length: 20}, () => api.styleLink());
assert.equal(new Set(links).size, 20);
for (const link of links) {
    assert.equal(link.tag, 'link');
    assert.equal(link.attrs.rel, 'stylesheet');
    assert.match(link.attrs.href, /^\/luci-static\/resources\/view\/roamd\/roamd\.css\?v=/);
    assert.equal(link.attrs.id, undefined);
}
console.log('PASS: each render receives a fresh, view-owned stylesheet');
"""
    subprocess.run(['node', '-e', js, str(VIEW / 'common.js')], check=True)
    for name in ('common.js', 'mesh.js', 'roamd.js'):
        subprocess.run(['node', '--check', str(VIEW / name)], check=True)
    print('PASS: Mesh, roaming controller and read-only node render paths')


if __name__ == '__main__':
    main()
