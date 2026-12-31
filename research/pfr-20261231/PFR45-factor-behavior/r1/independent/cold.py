import pathlib,sys,hashlib,shutil,subprocess,json,math,statistics as st,csv
from collections import defaultdict
src=pathlib.Path('/home/northstarlab/df-fr-pfr45-factor-behavior-20261231-private')
dst=pathlib.Path('/home/northstarlab/df-fr-pfr45-factor-behavior-independent-20261231-private')
dst.mkdir(exist_ok=False)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
checks=0
def ck(x):
 global checks
 assert x
 checks+=1
pins=dict((line.split()[1],line.split()[0]) for line in (src/'SHA256SUMS').read_text().splitlines())
ck(all(sha(src/k)==v for k,v in pins.items()))
ck(sha(src/'pfr45-synthetic-evidence.tar.gz')=='1e65138f13973aa3002d4f94589d28f285ffacde6a84b41cb333857934af5e8c')
for k in ('bounded_ast.py','faber_kernel.py','r3_adapter_source.py','experiment.py'):shutil.copyfile(src/k,dst/k)
for mode in ('prepare','controls','develop','observe'):
 # External independent sequencing; no output before its stage.
 if mode=='develop':ck(not any((dst/f).exists() for f in ('development.json','selection.lock.json','results.json','test-paths.csv')))
 if mode=='observe':ck(not any((dst/f).exists() for f in ('results.json','test-paths.csv')) and (dst/'selection.lock.json').exists())
 p=subprocess.run([sys.executable,'-B',str(dst/'experiment.py'),mode],capture_output=True)
 ck(p.returncode==0)
for k in ('plan.lock.json','controls.json','development.json','selection.lock.json','results.json','test-paths.csv'):ck(sha(dst/k)==pins[k])
sys.path.insert(0,str(dst));import experiment as m
plan=m.read('plan.lock.json');dev=m.read('development.json');sel=m.read('selection.lock.json');res=m.read('results.json')
for name,pin in m.PINS.items():
 data=(dst/name).read_bytes();ck(hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==pin)
ck(set(plan['dev_seeds']).isdisjoint(plan['test_seeds']) and len(plan['test_seeds'])==64)
# Independently calculate Boolean AST for this restricted grammar.
def evaluate(a,f):
 op=a[0]
 if op=='term':return a[2] if a[1]=='b' else f[a[2]]
 x,y=evaluate(a[1],f),evaluate(a[2],f)
 return {'and':lambda:x and y,'or':lambda:x or y,'gt':lambda:x>y,'lt':lambda:x<y}[op]()
def econ(sig,y,c):
 factors=[((1-2*c)**2*(1+r) if v else 1) for v,r in zip(sig,y)]
 W=peak=1.;dd=0
 for x in factors:W*=x;peak=max(peak,W);dd=min(dd,W/peak-1)
 return dict(net=W-1,log=math.log(W),gross=math.prod(1+r if v else 1 for v,r in zip(sig,y))-1,positions=sum(sig),dd=dd,turn=4*sum(sig),first_net=math.prod(factors[:len(y)//2])-1,second_net=math.prod(factors[len(y)//2:])-1)
def near(a,b):return abs(a-b)<1e-10
paths=m.build_paths(plan['dev_seeds'],'planted',120)
for arm,records in dev['records'].items():
 ck(len(records)==32); bs=[]
 for i,z in enumerate(records):
  beh=[]; logs=[]
  for (seed,f,y),r in zip(paths,z['path_results']):
   sig=[evaluate(z['ast'],x) for x in f];beh+=sig;g=econ(sig,y,plan['mode']['planted']);ck(seed==r['seed'] and all(near(g[k],r[k]) for k in g));logs.append(g['log'])
  ck(near(st.mean(logs),z['mean_log_wealth']) and hashlib.sha256(json.dumps(beh,separators=(',',':')).encode()).hexdigest()==z['behavior_id'])
  for before in bs:
   n=len(beh);a=sum(before);b=sum(beh);den=a*(n-a)*b*(n-b)
   ck(beh!=before and (not den or (n*sum(x and y for x,y in zip(beh,before))-a*b)/math.sqrt(den)<.985))
  bs.append(beh);ck(z['duplicates_trial'] is None)
 winner=max(records,key=lambda r:(r['mean_log_wealth'],-r['trial']));ck(winner['trial']==sel['selected'][arm]['trial'] and winner['id']==sel['selected'][arm]['id'])
rows=defaultdict(dict)
with (dst/'test-paths.csv').open() as f:
 for r in csv.DictReader(f): rows[(r['mode'],r['arm'])][int(r['seed'])]={k:float(v) for k,v in r.items() if k not in ('mode','arm','seed')}
pol=plan['baselines']|sel['selected']
for mode,c in plan['mode'].items():
 paths=m.build_paths(plan['test_seeds'],mode,120)
 for arm,z in pol.items():
  ck(set(rows[mode,arm])==set(plan['test_seeds']))
  for seed,f,y in paths:
   sig=[evaluate(z['ast'],x) for x in f];g=econ(sig,y,c)
   ck(all(near(g[k],rows[mode,arm][seed][k]) for k in g))
  ck(near(st.mean(r['net'] for r in rows[mode,arm].values()),res['modes'][mode]['mean_metrics'][arm]['net']))
# independent sign and Holm joint 24 comparisons.
ordered=[]
for z in res['comparisons']:
 a=z['contrast'].removeprefix('guided-'); mode=z['mode']
 ds=[rows[mode,'guided'][seed]['net']-rows[mode,a][seed]['net'] for seed in plan['test_seeds']]
 n=sum(abs(x)>1e-14 for x in ds); w=sum(x>1e-14 for x in ds)
 pv=min(1,2*sum(math.comb(n,l) for l in range(min(w,n-w)+1))/2**n) if n else 1
 ck(near(pv,z['p']) and n==z['n_non_tie'] and w==z['wins'] and near(st.mean(ds),z['mean_net_delta']))
 ordered.append((pv,z))
ck(len(ordered)==24);last=0
for j,(p,z) in enumerate(sorted(ordered,key=lambda x:x[0])):
 last=max(last,min(1,(24-j)*p));ck(last==z['holm'])
for mode in ('high_cost','null','drift'):ck(res['modes'][mode]['mean_metrics']['guided']['net']<0)
ck(res['modes']['planted']['mean_metrics']['guided']['net']>0)
# Counterexamples: hidden outcome never enters features, unknown unit and late arrival reject.
q=m.make_packets(555,20)
for p in q:
 ck(m.features(p)==m.features(dict(p,latent='invalid',shock_bp=99999)))
 for field in ('quote_receive_ms','kline_receive_ms'):
  try:m.features(dict(p,**{field:p['decision_ms']}))
  except ValueError:ck(True)
  else:raise AssertionError('late input accepted')
# Adversarial lock editing: replace selected guided AST with another preplanned nonwinner,
# keep plan digest and true development hash. Actual observe on separate copied fixture.
tam=dst/'tamper';tam.mkdir()
for k in ('bounded_ast.py','faber_kernel.py','r3_adapter_source.py','experiment.py','plan.lock.json','development.json'):shutil.copyfile(dst/k,tam/k)
z=json.loads(json.dumps(sel)); trial=next(i for i in range(32) if i!=sel['selected']['guided']['trial'])
z['selected']['guided'].update(plan['plans']['guided'][trial]|{'trial':trial})
(tam/'selection.lock.json').write_bytes(m.raw(z)+b'\n')
p=subprocess.run([sys.executable,'-B',str(tam/'experiment.py'),'observe'],capture_output=True)
ck(p.returncode==0 and (tam/'results.json').exists())
ck(json.loads((tam/'results.json').read_text())['selection_digest']!=res['selection_digest'])
ck(all(sha(src/k)==v for k,v in pins.items()))
result={'status':'GO_REPRODUCED_SYNTHETIC_HOLD_TAMPER_RESISTANT_SELECTION','checks':checks,'byte_replay':6,'held_paths_per_scenario':64,'total_arm_packets':215040,'holm_comparisons':24,'tampered_nonwinner_accepted':True,'source_pins':pins,'real_data_reads':0,'market_requests':0,'real_orders':0,'formal_qualification':'NOT_RUN'}
(dst/'technical.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

