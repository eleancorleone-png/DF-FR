import json,gzip,base64,hashlib,runpy,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent; repo=Path(sys.argv[1]);p=repo/'research/financial-lab'
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
assert sha((ROOT/'fast.py').read_bytes())=='9fc4fa6323b68107b3f6843309183bfb8e4657f1395808e8bd2da8923e08b9d3';F=runpy.run_path(str(ROOT/'fast.py'));assert np.__version__=='2.3.5'
d=json.loads((p/'DF-FR-030-source-and-partial-evidence.json').read_text())['manifest.json'];raw=gzip.decompress(base64.b64decode(d['gzip_base64'],validate=True));assert sha(raw)=='75248976aa2033313fb90c036683a36835464eb6c70f74b1e39e88fbdbb56501';m=json.loads(raw)
ids=['a771fe7d0555153c4c0f059955bff5e8f5ee144f6736791e24f14278dff37142','ab1f8700ee2668e5cef4f3e6ba91bb763cf2b735eeb6dd36bd5d39e2a9b242c2']; by={c['case_id']:c for c in m['cases']}
cases=[];ledgers=[]
for seed in range(40100,40104):
 rows=F['rows'](seed,120);assert rows.shape==(120,8);q=rows.tolist()
 for i in ids:
  c=by[i];ast=c['ast'];assert F['astid'](ast)==c['candidate']
  close=rows[:,6][None,:];op=rows[:,3][None,:];sig=F['signals'](ast,close,op)[0];seq=[None if int(x)==-1 else int(x) for x in sig]
  case={'seed':seed,'scene':f'FR040-new-seed-{seed}','candidate':c['candidate'],'ast':ast,'rows_sha':F['digest'](q),'signal_sha':F['digest'](seq),'signals':seq}
  case['case_id']=sha(enc({k:case[k] for k in ['seed','candidate','rows_sha','signal_sha']}));case['rows']=q
  assert case['case_id'] not in by;cases.append(case)
  st=F['state'](1);ledger=[]
  for j in range(120):ledger.append(F['step'](st,close[:,j],sig[j:j+1])[0].tolist())
  ledgers.append({'case_id':case['case_id'],'ledger':ledger})
assert len(cases)==len({c['case_id'] for c in cases})==8
panel={'purpose':'synthetic_paired_execution_not_new_model_or_real_strategy','cases':cases}
fast={'cases':ledgers,'fields':14,'rows':960}
for n,o in [('panel.json',panel),('fast-ledger.json',fast)]:
 b=enc(o);dest=ROOT/n
 with dest.open('xb') as h:h.write(b)
 print(n,len(b),sha(b))
