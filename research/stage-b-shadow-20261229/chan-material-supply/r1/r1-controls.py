import supply as S,copy,json,importlib.util
from pathlib import Path
N=0
def check(v):
 global N;assert v;N+=1
def refused(m,ctx):
 try:S.candidates(m,ctx)
 except ValueError as e:check(str(e)=='MANIFEST_CONTENT_MISMATCH')
 else:raise AssertionError('MANIFEST_MUTATION_ACCEPTED')
m=S.read_manifest()
ctx={'purpose':'SYNTHETIC_ENGINEERING','timeframe_seconds':86400,'market_domain':'SPOT_STYLE_LONG_CASH_REFERENCE_ONLY','same_symbol_source':True,'contiguous_warmup_proved':True}
oldp=Path.home()/'df-fr-chan-material-supply-20261229-private'
old=json.loads((oldp/'candidate-material.json').read_bytes())
check(S.sha(S.R/'material.json')==S.sha(oldp/'material.json'))
cs=S.candidates(m,ctx);check(cs==old['entries'])
a=copy.deepcopy(m);a['context']['target_fraction']='1/2';refused(a,ctx)
a=copy.deepcopy(m);a['context']['timeframe_seconds']=86400.0;refused(a,ctx)
a=copy.deepcopy(m);a['context']['warmup']=True;refused(a,ctx)
a=copy.deepcopy(m);a['entries'][0]['signal_key']='sealed';refused(a,ctx)
a=copy.deepcopy(m);a['entries'][0]['extra']=1;refused(a,ctx)
a=copy.deepcopy(m);del a['lineage'];refused(a,ctx)
a=copy.deepcopy(m);a['entries'].reverse();refused(a,ctx)
# Fixed synthetic differential only; no historical or economic rerun.
spec=importlib.util.spec_from_file_location('old_supply',oldp/'supply.py');orig=importlib.util.module_from_spec(spec);spec.loader.exec_module(orig)
ranges=[(10,20),(12,25),(14,22),(8,15),(9,11),(13,18),(15,30),(17,25),(9,14),(12,19)]
rows=[[lo,hi,lo,hi] for lo,hi in ranges*3]
check(S.targets(m,ctx,rows)==orig.targets(m,ctx,rows))
check(cs[1]['parent_id']==cs[0]['candidate_id'])
check(S.candidates(dict(reversed(list(m.items()))),ctx)==cs)
out={'status':'PASS_R1_MANIFEST_IDENTITY_FIX_ONLY','checks':N,'old_manifest_unchanged':True,'old_candidate_ids_unchanged':True,'synthetic_targets_equal':True,'new_market_requests':0,'actual_market_rows':0,'economic_scoring_runs':0,'real_orders':0,'live_consumption':'HOLD_DAILY_STATE_NOT_CONNECTED'}
with (S.R/'technical-r1.json').open('x') as f:json.dump(out,f,sort_keys=True)
with (S.R/'candidate-material.json').open('x') as f:json.dump(old,f,sort_keys=True)
print(json.dumps(out,sort_keys=True))
