"""MRL-01C manual user-triggered recovery; reuse frozen A/B algorithm with new dates only."""
import pathlib,sys,json,hashlib,subprocess
P=pathlib.Path(__file__).resolve().parent
plan=json.loads((P/'freeze.json').read_bytes())
root=P.parent
items=[("BTC","df-fr-mrl01a-private","btc.csv","2305fe878af70f3580e7570def5b147c9a98950414a3ce999b2f5e0909a26bbb"),
       ("ETH","df-fr-mrl01b-private","eth.csv","bf9b6ded46520be1f57cca774bbeddd4e2637f4d2b77267838034da31635d527")]
for asset,old,filename,source_hash in items:
    old=root/old
    raw=old/filename
    expected=next(x for x in plan['assets'] if x['name']==asset)
    with raw.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==expected['file_sha256']
    src=(old/'study.py').read_bytes()
    assert hashlib.sha256(src).hexdigest()==source_hash
    code=src.decode()
    oldread="raw=(P/'btc.csv').read_bytes()" if asset=="BTC" else "raw=(P/Path(f['source']['path']).name).read_bytes()"
    assert code.count(oldread)==1
    code=code.replace(oldread,"raw=Path(__import__('sys').argv[1]).read_bytes()")
    f=json.loads((old/'freeze.json').read_bytes())
    assert f['source']['git_blob_sha']==expected['file_git_blob'] and f['dates']['start']==expected['start']
    f['id']=plan['id']+'-'+asset
    for k in ('development_end','holdout_start','holdout_end'): f['dates'][k]=plan[k]
    out=P/asset.lower()
    out.mkdir(exist_ok=False)
    (out/'study.py').write_text(code)
    (out/'freeze.json').write_text(json.dumps(f,indent=2)+'\n')
    proc=subprocess.run([sys.executable,'-B',str(out/'study.py'),str(raw)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
    (out/'result.json').write_bytes(proc.stdout)
    (out/'stderr.txt').write_bytes(proc.stderr)
    if proc.returncode: raise RuntimeError(f'{asset} code {proc.returncode}: '+proc.stderr.decode()[-500:])
    r=json.loads(proc.stdout)
    assert r['holdout_targets']==120 and r['source_sha256']==expected['file_sha256']
    assert r['first_forecast_boundary']['last_input_label']=='2025-12-30'
    assert r['last_information_label']=='2026-04-28'
    print(json.dumps({'asset':asset,'result_sha256':hashlib.sha256(proc.stdout).hexdigest(),'result':r},sort_keys=True))
