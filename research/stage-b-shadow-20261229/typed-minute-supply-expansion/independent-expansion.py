import sys,json,hashlib
from pathlib import Path
from collections import Counter
from df_fr_runtime import typed_rank_generator as G,typed_rank_contract as C
R=Path(__file__).parent;n=0
def ck(x):
 global n
 assert x
 n+=1
def calc(a,f):
 op=a[0]
 if op=='term':return a[2] if a[1]=='b' else f[a[2]] if a[2] in f else int(a[2])
 z=[calc(x,f) for x in a[1:]]
 return {'gt':lambda:z[0]>z[1],'lt':lambda:z[0]<z[1],'and':lambda:z[0] and z[1],'or':lambda:z[0] or z[1],'not':lambda:not z[0],'add':lambda:z[0]+z[1],'sub':lambda:z[0]-z[1],'abs':lambda:abs(z[0])}[op]()
def unit(a):
 return not(a[0]=='term' and a[1]=='n' and a[2] in ('1','-1')) and (a[0]=='term' or all(unit(x) for x in a[1:]))
def scene(mode):
 rows=[];prev=100
 for i in range(64):
  if mode==0:c=100+2*i if i<30 else 159-2*(i-29);o=prev+i%3-1
  elif mode==1:c=100+(i*13)%17-8;o=prev+i%5-2
  else:c=100+(i*i*7)%29-14;o=prev+(i*3)%7-3
  rows.append((o,c));prev=c
 out=[None]*5
 for i,(o,c) in enumerate(rows[5:],5):out.append(dict(body=c-o,delta1=c-rows[i-1][1],delta5=c-rows[i-5][1]))
 return out
ff=[scene(i) for i in range(3)]
def behavior(a):return [[None if f is None else calc(a,f) for f in s] for s in ff]
def hashb(a):return G.digest(behavior(a))
old_path=R.parent/'df-fr-wide-shadow-seeds-20261229-private/candidate-seeds.json'
old=json.loads(old_path.read_bytes())['rows'];old_ids={r['native_candidate_id'] for r in old};old_bh={hashb(r['ast']) for r in old}
z=json.loads((R/'attempts.json').read_bytes());t=json.loads((R/'technical.json').read_bytes());mat=json.loads((R/'candidate-material.json').read_bytes())
ck(len(z)==64 and len(old_ids)==12)
ck(mat['prior_seed_sha256']==hashlib.sha256(old_path.read_bytes()).hexdigest() and mat['protocol_sha256']==hashlib.sha256((R/'protocol.json').read_bytes()).hexdigest())
keep=[]
for arm in ('native_random','seed_structural_variation'):
 rows=[r for r in z if r['arm']==arm];seen=set(old_ids);bh=set(old_bh)
 ck([r['attempt'] for r in rows]==list(range(1,33)))
 ck(Counter(r['status'] for r in rows)==t['counts'][arm])
 for r in rows:
  op=r['operation'];pa=r['parent_ids'];i=r['attempt']
  ck((op=='RANDOM' and not pa) if arm=='native_random' else (op=='CROSS' and len(pa)==2 if i<=16 else op=='MUTATE' and len(pa)==1))
  ck(set(pa)<=old_ids)
  a=r['ast'];cid=r['candidate_id']
  ck(G.contentid(a)==C.astid(a)==cid and G.validate_ast(a)==C.ast_count(a))
  if not unit(a):expected='UNBOUND_NUMERIC_CONSTANT'
  elif cid in seen:expected='STRUCTURAL_DUPLICATE'
  else:
   seen.add(cid);val=hashb(a);ck(val==r['synthetic_behavior_sha256'])
   if val in bh:expected='FIXTURE_BEHAVIOR_DUPLICATE'
   else:bh.add(val);expected='RETAINED_RESEARCH_ONLY';keep.append(r)
  ck(expected==r['status'])
ck(len(keep)==4 and len({r['candidate_id'] for r in keep})==len({r['synthetic_behavior_sha256'] for r in keep})==4)
ck({r['candidate_id'] for r in keep}=={r['candidate_id'] for r in mat['entries']})
for r in keep:
 a=r['ast'];b=behavior(a)
 for s,expected in zip(ff,b):
  ck([None if f is None else calc(a,{k:v*13 for k,v in f.items()}) for f in s]==expected)
out=dict(status='PASS_NATIVE_RECORDED_EQUAL_ATTEMPT_SYNTHETIC supply_ONLY',checks=n,attempts=64,new_behaviors=4,old_seed_count=12,market_requests=0,economic_scoring=False,live_consumer_connected=False)
(R/'independent-expansion-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))
