import pathlib,sys,hashlib,shutil,subprocess,json,math,statistics as st,itertools,random
src=pathlib.Path('/home/northstarlab/df-fr-pfr06-exposure-group-allocation-20261231-private')
dst=pathlib.Path('/home/northstarlab/df-fr-pfr06-exposure-group-allocation-independent-20261231-private')
dst.mkdir(exist_ok=False)
files=['protocol.json','pfr06.py','faber_reused.py','REPORT.md','run1/raw.json','run1/summary.json','run1/receipt.json']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
pins={f:sha(src/f) for f in files}
for f in files[:3]:shutil.copyfile(src/f,dst/f)
prior=pathlib.Path('/mnt/d/Backup/Documents/ChatGPT/DF-FR-NodeProbe/2026-12-31/df-fr-shadow-economic-evidence-independent-r1-cold/new_bundle/_faber.py')
assert prior.read_bytes()==(dst/'faber_reused.py').read_bytes()
assert sha(prior)=='77a0ca5cb7907df779dc5b89fef6d849c7af969ddb0171d44a89da98b8cf72f6'
p=subprocess.run([sys.executable,'-B',str(dst/'pfr06.py'),str(dst/'fresh')],capture_output=True,text=True)
assert p.returncode==0,p.stderr
for f in ('raw.json','summary.json','receipt.json'):assert (dst/'fresh'/f).read_bytes()==(src/'run1'/f).read_bytes()
sys.path.insert(0,str(dst));import pfr06 as m
P=m.P; raw=json.loads((dst/'fresh/raw.json').read_text()); checks=0
def ck(q):
 global checks
 assert q
 checks+=1
def near(x,y):return abs(x-y)<1e-10
def independent(arm,dev,test,c):
 # Independently estimate moments and use the analytic worst-case covariance upper bound
 fits={}
 for k in (0,1):
  rows=[r for state,r in dev if state==k]
  a,b=zip(*(r[:2] for r in rows)); n=len(rows)
  means=[sum(x)/n for x in (a,b)]
  sig=[math.sqrt(sum((x-u)**2 for x in seq)/(n-1)) for seq,u in zip((a,b),means)]
  fits[k]=([u-2.58*s/math.sqrt(n) for u,s in zip(means,sig)],sig)
 single=0 if sum(r[0] for _,r in dev)>=sum(r[1] for _,r in dev) else 1
 weights=[(a/8,b/8,(8-a-b)/8) for a in range(7) for b in range(7) if a+b<=8]
 prev=(0.,0.,1.); W=G=peak=1.; fee=turn=dd=0.; nc=0; ts=[]
 def apply(w,r):
  nonlocal prev,W,G,fee,turn,dd,peak
  t=sum(abs(a-b) for a,b in zip(w,prev)); v=sum(a*b for a,b in zip(w,r))
  fee+=W*c*t;turn+=t; W=W*(1-c*t)*(1+v);G*=1+v
  peak=max(peak,W);dd=max(dd,1-W/peak)
  prev=tuple(a*(1+b)/(1+v) for a,b in zip(w,r))
 for state,r in test:
  if arm=='CASH':w=(0.,0.,1.)
  elif arm=='EQUAL_GROUP_STATIC':w=(.5,.5,0.)
  elif arm=='EQUAL_LABEL_STATIC':w=(2/3,1/3,1-2/3-1/3)
  elif arm=='SINGLE_DEV':w=(.75,0,.25) if single==0 else (0,.75,.25)
  else:
   lo,sig=fits[state]
   opts=weights+([prev] if max(prev[:2])<=.75+1e-12 else [])
   def val(w):
    x,y,_=w
    return (x*lo[0]+y*lo[1]-4*(x*sig[0]+y*sig[1])**2-c*sum(abs(a-b) for a,b in zip(w,prev))-2*c*(x+y),-x-y,-x)
   w=max(opts,key=val)
  ts.append(w);nc+=sum(w[:2])>1e-12;apply(w,r)
 apply((0.,0.,1.),(0.,0.,0.))
 return dict(net=W-1,gross_path_counterfactual_no_fee=G-1,fees_initial_capital_fraction=fee,l1_turnover=turn,block_close_max_dd=dd,noncash_decisions=nc),ts
# Independent accounting and optimizer across every path and every arm, preserving all cells.
seeds=set()
for row in raw:
 d=m.make_data(row['scenario'],row['train_seed'],192,'dev')
 t=m.make_data(row['scenario'],row['test_seed'],64,'test');c=row['fee_bp_l1']/10000
 ck(row['train_seed']!=row['test_seed']);seeds.add((row['train_seed'],row['test_seed']))
 for arm,r in row['arms'].items():
  a,ts=independent(arm,d,t,c)
  ck(all(near(a[k],r[k]) for k in a))
  ck(all(abs(sum(w)-1)<1e-10 and min(w)>-1e-10 and max(w[:2])<=.75+1e-12 for w in ts))
  if arm=='ROBUST_GROUP':
   actual=m.run(arm,d,t,c,True)['targets']
   ck(all(all(near(a,b) for a,b in zip(x,y)) for x,y in zip(actual,ts)))
ck(len(seeds)==160 and len(set(x for pair in seeds for x in pair))==320)
# adversarial exact identity and unsupported label/product/semantic
for bad in ({'A1':('A','ARTIFICIAL.A.PERP','long_unit_v1'),'B1':m.IDENTITIES['B1']},{'A1':('A',m.IDENTITIES['A1'][1],'short'),'B1':m.IDENTITIES['B1']},{'A1':m.IDENTITIES['A1'],'B1':m.IDENTITIES['B1'],'A3':m.IDENTITIES['A1']},{'A1':m.IDENTITIES['A1']}):
 try:m.groups(bad)
 except ValueError:ck(True)
 else:raise AssertionError('accepted wrong economic identity')
# Prefix causality and exact identity multiplicity, both costs.
d=m.make_data('stable',123,192,'dev');t=m.make_data('stable',456,64,'test')
for c in (.0002,.0035):
 f=m.fit(d)
 for k in (0,1):
  for w in m.GRID+((.33,.44,.23),):
   a=m.decide('ROBUST_GROUP',w,k,f,0,c)
   ck(a==m.decide('ROBUST_GROUP',w,k,f,0,c,{'A2':m.IDENTITIES['A2'],'B1':m.IDENTITIES['B1']}))
 for cut in (0,1,7,31,63):
  tt=t[:cut]+tuple((s,(.1,-.1,0)) for s,r in t[cut:])
  a=m.run('ROBUST_GROUP',d,t,c,True)['targets'];b=m.run('ROBUST_GROUP',d,tt,c,True)['targets']
  ck(a[:cut+1]==b[:cut+1])
 # Only prior drift can influence next choice; no trading cost for exact retained exposure.
 w=(.33,.44,.23);n,t0,dr,g=m.settle(w,w,(0,0,0),c);ck(n==0 and t0==0)
 # Construct inert optimum as off-grid previous weights via sufficiently expensive move.
 fits={k:((0.,0.),(0.,0.),0.,96) for k in (0,1)}
 # cash vs retained tie after exit penalty: tie policy may choose cash; test inclusion by nonzero mean that makes inert strictly preferable.
 fits={k:((c,c),(0.,0.),0.,96) for k in (0,1)}
 ck(m.decide('ROBUST_GROUP',w,0,fits,0,c)==w)
# Summaries independently reconstructed by paired rows.
summary=json.loads((dst/'fresh/summary.json').read_text())
for cell in summary:
 rr=[r for r in raw if r['scenario']==cell['scenario'] and r['fee_bp_l1']==cell['fee_bp_l1']]
 ck(len(rr)==32 and cell['n_paired_paths']==32)
 for arm in P['arms']:
  xs=[r['arms'][arm]['net'] for r in rr]; ck(near(st.mean(xs),cell['arms'][arm]['net']))
  if arm!='ROBUST_GROUP':
   dd=[r['arms']['ROBUST_GROUP']['net']-r['arms'][arm]['net'] for r in rr]; z=cell['robust_group_minus'][arm]
   ck(near(st.mean(dd),z['mean']) and st.median(dd)==z['median'] and sum(v>0 for v in dd)==z['positive_paths'] and sum(v<0 for v in dd)==z['negative_paths'])
 if cell['scenario'].startswith('null'):ck(cell['arms']['ROBUST_GROUP']['any_noncash_paths']==0)
 if cell['scenario']=='semantic_reversal':ck(cell['arms']['ROBUST_GROUP']['net']<0)
 if cell['scenario'] in ('stable','correlation_shift') and cell['fee_bp_l1']==35:ck(cell['robust_group_minus']['EQUAL_GROUP_STATIC']['mean']<0)
ck(all(sha(src/f)==h for f,h in pins.items()))
result={'status':'GO_SCOPED_SYNTHETIC_ONLY','checks':checks,'paired_paths_per_cell':32,'unique_seed_pairs':160,'arm_paths':1600,'byte_replay':3,'faber_prior_sha256':sha(prior),'source_pins':pins,'real_data_reads':0,'market_requests':0,'real_orders':0,'formal_qualification':'NOT_RUN'}
(dst/'technical.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

