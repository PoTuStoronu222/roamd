#!/usr/bin/env python3
"""Generate a strict, reproducible matrix for supported stable OpenWrt branches."""
import json, pathlib, re, sys
root=pathlib.Path(__file__).resolve().parents[1]
def matrix():
    branches={}
    for line in (root/'targets/branches.txt').read_text().splitlines():
        if not line.strip(): continue
        b,r=line.split()
        assert re.fullmatch(r'\d+\.\d+', b) and r.startswith(b+'.') and b not in branches, line
        branches[b]=r
    jobs=[]
    for b,r in branches.items():
        seen=set()
        for line in (root/f'targets/{b}.txt').read_text().splitlines():
            if not line.strip(): continue
            arch,target=line.split()
            assert re.fullmatch(r'[A-Za-z0-9_-]+',arch) and arch not in seen, line
            assert re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_-]+',target), line
            seen.add(arch)
            jobs.append(dict(branch=b,release=r,arch=arch,target=target,format='apk' if b=='25.12' else 'ipk'))
    return jobs
jobs=matrix()
# First validate each package manager/release on a different architecture.
smoke_arch={'23.05':'mipsel_24kc','24.10':'arm_cortex-a7_neon-vfpv4','25.12':'aarch64_cortex-a53'}
smoke=[j for j in jobs if j['arch']==smoke_arch[j['branch']]]
assert len(smoke)==len(smoke_arch)
mode=sys.argv[1] if len(sys.argv)>1 else 'all'
assert mode in ('all','smoke','remaining')
print(json.dumps(smoke if mode=='smoke' else [j for j in jobs if j not in smoke] if mode=='remaining' else jobs,separators=(',',':')))
