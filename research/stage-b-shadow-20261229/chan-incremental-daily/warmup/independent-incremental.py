import sys,json,hashlib,importlib.util,stat,random
from pathlib import Path
sys.dont_write_bytecode=True
import incremental as I
R=Path(__file__).parent
P=Path.home()/'df-fr-daily-prototype-public-warmup-20261229-private'
SROOT=Path.home()/'df-fr-chan-material-supply-r1-20261229-private'
CROOT=Path.home()/'df-fr-daily-arrival-consumer-20261229-private'
sys.path.insert(0,str(SROOT));import supply as S
n=0
def ck(x):
 global n
 if not x:raise AssertionError('LOCAL_CHECK')
 n+=1
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
 ck(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600)
 return json.loads(p.read_bytes())
def run():
 m=S.read_manifest();old=S.source(m);candidate=load(SROOT/'candidate-material.json')
 ck(sha(R/'incremental.py')=='a0b53ca5ea1639bf680d13b7e7a84a17223a7c021fc92f454c62e48eb897ee48')
 ck(sha(SROOT/'supply.py')=='29d52f93480f788835e7c0664f35a694b557b2ba501897bd76673a74160aae92')
 private=load(R/'chan-state.private.json');b=load(P/'binding.private.json');orig=load(P/'warmup-state.private.json');receipt=load(P/'request-receipt.private.json');pl=load(CROOT/'binding-lock.private.json')
 ck(private['scope']=='EXPOSED_PREHEAT_ONLY' and private['observation_count']==0 and private['real_orders']==0)
 ck(private['source_binding']==b and private['last_open_ms']==orig['last_open_ms'] and private['state']['count']==60)
 ck(private['candidate_ids']==[x['candidate_id'] for x in candidate['entries']] and private['material_sha256']==sha(SROOT/'material.json'))
 ck(private['origin_preheat_sha256']==sha(P/'daily-klines.private.json') and private['origin_state_sha256']==sha(P/'warmup-state.private.json')==pl['origin_state_sha256'] and sha(P/'binding.private.json')==pl['origin_binding_sha256'])
 raw=load(P/'daily-klines.private.json')
 ck(len(raw)==60 and len({r[0] for r in raw})==60)
 ck(all(r[0]==b['warmup_start_ms']+i*86400000 and r[6]==r[0]+86400000-1 for i,r in enumerate(raw)))
 rows=[list(map(float,a[1:5])) for a in raw]
 def compare(rows):
  bars=[old.T.Bar(i+1,*r) for i,r in enumerate(rows)];sig,ev=old.states(bars)
  st=I.fresh();events=[]
  for i,r in enumerate(rows):
   st,e=I.step(st,r);st=json.loads(json.dumps(st,allow_nan=False))
   ck(st['raw_pivot']==sig['raw_pivot'][i] and st['sealed']==sig['sealed'][i])
   ck(len(st['tail'])<=3 and len(st['raw_tail'])<=2)
   if e:events.append(e)
  ck(events==[e for e in ev if e['kind']=='RIGHT_BAR_SEALED'])
  return st
 ck(compare(rows)==private['state'])
 # Independent synthetic equal-boundary and nested inclusion chain.
 compare([[l,h,l,h] for l,h in [(20,20),(20,21),(21,21),(20,21),(19,20),(19,19),(18,19),(20,22),(21,21)]*3])
 out=dict(status='PASS_INDEPENDENT_LOCAL_EXPOSED_PREHEAT_ONLY',checks=n,actual_warmup_bars=60,synthetic_bars=27,source_values_output=0,signal_values_output=0,data_hashes_output=0,economic_scoring=False,new_get=0,observation_count=0,live_consumption='NOT_CONNECTED')
 (R/'independent-incremental-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
 print(json.dumps(out,sort_keys=True))
try:run()
except Exception:print('LOCAL_INDEPENDENT_HOLD');sys.exit(1)
