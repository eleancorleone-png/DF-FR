import sys,json,copy,hashlib,importlib.util
from pathlib import Path
sys.dont_write_bytecode=True
import supply as S
R=Path(__file__).parent;OLD=R.parent/'df-fr-chan-material-supply-20261229-private'
m=S.read_manifest();ctx={'purpose':'SYNTHETIC_ENGINEERING','timeframe_seconds':86400,'market_domain':'SPOT_STYLE_LONG_CASH_REFERENCE_ONLY','same_symbol_source':True,'contiguous_warmup_proved':True}
n=0
def ck(b):
 global n
 assert b
 n+=1
ck(S.sha(R/'supply.py')=='29d52f93480f788835e7c0664f35a694b557b2ba501897bd76673a74160aae92')
ck((R/'material.json').read_bytes()==(OLD/'material.json').read_bytes())
ck((R/'candidate-material.json').read_bytes()==(OLD/'candidate-material.json').read_bytes())
cs=S.candidates(m,ctx);ck(cs==json.loads((OLD/'candidate-material.json').read_bytes())['entries'])
for key,val in [('target_fraction','1/8'),('timeframe_seconds',86400.0),('warmup',23.0)]:
 bad=copy.deepcopy(m);bad['context'][key]=val
 try:S.candidates(bad,ctx)
 except ValueError as e:ck(str(e)=='MANIFEST_CONTENT_MISMATCH')
 else:ck(False)
bad=copy.deepcopy(m);bad['entries'][0]['signal_key']='sealed'
try:S.candidates(bad,ctx)
except ValueError as e:ck(str(e)=='MANIFEST_CONTENT_MISMATCH')
else:ck(False)
a=importlib.util.spec_from_file_location('old_supply_diff',OLD/'supply.py');o=importlib.util.module_from_spec(a);a.loader.exec_module(o)
ranges=[(10,20),(12,25),(14,22),(8,15),(9,11),(13,18),(15,30),(17,25),(9,14),(12,19)]
rows=[[lo,hi,lo,hi] for lo,hi in ranges*3]
ck(S.targets(m,ctx,rows)==o.targets(o.read_manifest(),ctx,rows))
out=dict(status='PASS_MANIFEST_BINDING_DELTA_ONLY',checks=n,old_manifest_and_material_unchanged=True,market_requests=0,economic_scoring_runs=0,live_consumption='HOLD')
(R/'independent-r1-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))
