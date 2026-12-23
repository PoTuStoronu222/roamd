#!/usr/bin/env python3
"""Fail-closed, read-only validation before reusing a complete, signed QA run."""
import gzip
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys

ROOT=pathlib.Path(__file__).resolve().parents[1]

def load(path):
    return json.loads(pathlib.Path(path).read_text())

def expected_names(matrix):
    names={f"roamd-qa-{j['branch']}-{j['arch']}" for j in matrix}
    assert len(names)==len(matrix)>0
    return names

def verify_metadata(run, jobs, artifacts, matrix, repo, run_id):
    assert run['id']==int(run_id) and run['status']=='completed' and run['conclusion']=='success'
    assert run['path']=='.github/workflows/qa.yml', run.get('path')
    assert run['head_repository']['full_name'].lower()==repo.lower()
    assert run['head_branch'].startswith('dev/')
    sha=run['head_sha']; assert re.fullmatch(r'[0-9a-f]{40}',sha)
    expected=expected_names(matrix)
    assert jobs['total_count']==len(jobs['jobs'])==len(expected)+1
    assert all(j['status']=='completed' and j['conclusion']=='success' for j in jobs['jobs'])
    assert artifacts['total_count']==len(artifacts['artifacts'])==len(expected)
    assert {a['name'] for a in artifacts['artifacts']}==expected
    for a in artifacts['artifacts']:
        assert not a['expired'] and re.fullmatch(r'sha256:[0-9a-f]{64}',a['digest'])
        assert a['workflow_run']['id']==int(run_id) and a['workflow_run']['head_sha']==sha
    return sha

def verify_feed(d,j,version,bin_dir):
    fmt=j['format']; assert fmt in ('apk','ipk')
    required={'Packages','Packages.gz','Packages.sig','SHA256SUMS'}
    if fmt=='apk': required.add('packages.adb')
    files={p.name for p in d.iterdir()}
    packages={p.name for p in d.glob('*.'+fmt)}
    assert len(packages)==3 and files==packages|required, (d,files)
    sums={}
    for line in (d/'SHA256SUMS').read_text().splitlines():
        m=re.fullmatch(r'([0-9a-f]{64})  ([A-Za-z0-9_.+~-]+)',line)
        assert m and m[2] not in sums, (d,line)
        sums[m[2]]=m[1]
    assert set(sums)==files-{'SHA256SUMS'}
    for name,h in sums.items():
        assert hashlib.sha256((d/name).read_bytes()).hexdigest()==h,(d,name)
    assert gzip.decompress((d/'Packages.gz').read_bytes())==(d/'Packages').read_bytes()
    subprocess.run([str(bin_dir/'usign'),'-V','-m',str(d/'Packages'),'-p',str(ROOT/'keys/roamd-usign.pub'),'-x',str(d/'Packages.sig')],check=True)
    records={}
    for block in (d/'Packages').read_text().strip().split('\n\n'):
        fields=dict(line.split(': ',1) for line in block.splitlines() if ': ' in line and not line.startswith(' '))
        name=fields['Package']
        assert name not in records and fields['Version']==version
        filename=fields['Filename']
        assert filename in packages and fields['SHA256sum']==sums[filename]
        assert int(fields['Size'])==(d/filename).stat().st_size
        assert fields['Architecture']==j['arch'] if name=='roamd' else fields['Architecture'] in ('all','noarch')
        records[name]=filename
    assert set(records)=={'roamd','luci-app-roamd','luci-i18n-roamd-ru'}
    assert set(records.values())==packages
    if fmt=='apk':
        subprocess.run([str(bin_dir/'apk'),'--keys-dir',str(ROOT/'keys'),'verify',*[str(d/p) for p in sorted(packages)],str(d/'packages.adb')],check=True)
    print(f"Verified {d.name}: 3 packages, signed manifest"+(", APK and native index signatures" if fmt=='apk' else ""))

def verify_all(matrix, source, dest, version, bin_dir):
    names=expected_names(matrix)
    assert {p.name for p in source.iterdir()}==names
    assert not dest.exists(),dest
    # Verify everything before making a publication directory.
    for j in matrix: verify_feed(source/f"roamd-qa-{j['branch']}-{j['arch']}",j,version,bin_dir)
    dest.mkdir()
    for j in matrix:
        name=f"{j['branch']}-{j['arch']}"
        shutil.copytree(source/f"roamd-qa-{name}",dest/f"feed-{name}")
    print(f"Verified and staged {len(matrix)} signed platform feeds")

if __name__=='__main__':
    mode,*args=sys.argv[1:]
    if mode=='metadata':
        run,jobs,arts,matrix,repo,run_id=args
        print(verify_metadata(load(run),load(jobs),load(arts),load(matrix),repo,run_id))
    elif mode=='feeds':
        matrix,source,dest,version,bin_dir=args
        verify_all(load(matrix),pathlib.Path(source).resolve(),pathlib.Path(dest).resolve(),version,pathlib.Path(bin_dir).resolve())
    else:
        raise SystemExit('Unknown mode')
