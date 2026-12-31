"""Independent artificial DGP support and time/dependency arithmetic review."""
from pathlib import Path
import sys,json,math,statistics as st,hashlib
import numpy as np
R=Path.home()/'df-fr-pfr02-e01-c-support-synthetic-20270101-r2'
PINS={'experiment.py':'9fa98ce5f8e7bfe34f364a2111c7d824679dc86d43ffcecb0b8c5566345ea47a','controls.py':'3b37a9d7626b19b5167d34cdf08f181e3b9824f1ddcaefc41670637e45505afe','protocol.json':'e38051b2719bd9caba68731a26cc69e0720cfd2dacf25d57c68e9c95c27ff45a','results.synthetic.json':'be4b1857619133d99d60ecc73d0800e6cfe3dddb967ddb7a905265d823973a01','README.md':'10746bdc4ea19ebe11477fd4c8b77c669cdb9dbdab57464587904101c5bbb789'}
nchecks=0
def ck(v):
 global nchecks
 if not v:raise AssertionError('INDEPENDENT_CHECK')
 nchecks+=1
def near(x,y):return math.isclose(x,y,rel_tol=2e-10,abs_tol=2e-12)
for n,h in PINS.items():ck(hashlib.sha256((R/n).read_bytes()).hexdigest()==h)
sys.path.insert(0,str(R));import experiment as E
P=json.loads((R/'protocol.json').read_bytes())
ck(P['min_support']==3 and P['mature_cut']=='origin <= t-3' and P['seeds']==48 and P['horizons']==[30,191] and P['scope']=='SYNTHETIC_ONLY_NO_FORMAL_GATE_CHANGE')
def support(w,origin):
 total=math.fsum(w);sums={}
 for a,b in zip(w,origin):sums[b//5]=sums.get(b//5,0)+a
 return total*total/math.fsum(a*a for a in w),total*total/math.fsum(a*a for a in sums.values())
def weighted(v):
 if not v:return None
 y,w,o=zip(*v);total=math.fsum(w);m=math.fsum(a*b for a,b in zip(y,w))/total
 ess,blocks=support(w,o);var=math.fsum(a*(b-m)**2 for a,b in zip(w,y))/total
 return m,max(.003,math.sqrt(var/max(blocks,1))),ess,blocks
def raw(v):
 if len(v)<3:return None
 return st.mean(v),st.stdev(v)/math.sqrt(len(v)),float(len(v)),float(len(v))
def gate(v):return v is not None and v[3]>=3
def shrink(l,p):
 if not gate(l) or not gate(p) or l[0]*p[0]<=0:return None
 a=min(.25,2/(l[3]+2))
 return (1-a)*l[0]+a*p[0],max(l[1],p[1])+a*abs(l[0]-p[0]),l[2],l[3]
def independent(seed,name,n):
 # Independently reconstruct RNG draws and artificial DGP.
 rng=np.random.default_rng(seed);x=rng.uniform(-2,2,191);shocks=rng.normal(0,.018,39);idio=rng.normal(0,.018,(191,4))
 tr=np.tile((.011*np.tanh(x))[:,None],(1,4))
 if name in ('negative_transfer','late_birth_negative_transfer'):tr[:,0]*=-1
 if name=='null':tr[:]=0.
 if name=='drift':tr[95:,0]*=-1
 y=tr+.65*idio+(shocks[np.arange(191)//5,None] if name=='correlated' else .30*idio[:,0:1])
 tx,tt,ty=E.world(seed,name);ck(np.array_equal(x,tx) and np.array_equal(tr,tt) and np.allclose(y,ty,rtol=0,atol=1e-15))
 birth=n*3//4 if name in ('late_birth','late_birth_negative_transfer') else 0
 recipe=lambda i:i//8 if name=='partition' else 0
 arms=P['arms'];prev={a:False for a in arms};wealth={a:1. for a in arms};locks={}
 counts={a:dict(offers=0,predictions=0,positive=0,false_positive=0,turns=0,squared_error=0.,oracle_squared_error=0.,support=0.,blocks=0.,common_error=0.,common_count=0) for a in arms}
 scarcity=dict(offers=0,time_lt3=0,short_life_lt3=0,hard_lt3=0,canonical_lt3=0,weighted_lt3=0,peer_available=0,transfer_disagrees=0)
 for t in range(n):
  origins=list(range(max(0,t-2)));eligible=t>=birth and x[t]>=-.4
  local=[i for i in origins if i>=birth and x[i]>=-.4];peers=[i for i in origins if i<birth and x[i]>=-.4]
  ck(not set(local)&set(peers) and all(i<=t-3 for i in local+peers))
  hard=[i for i in local if recipe(i)==recipe(t) and abs(x[i]-x[t])<=2]
  canon=[i for i in local if abs(x[i]-x[t])<=2]
  kernel=lambda i:math.exp(-.5*((x[i]-x[t])/.75)**2)
  lv=[(float(y[i,0]),kernel(i),i) for i in local if kernel(i)>=.05]
  pv=[(float(y[i,j]),kernel(i),i) for i in peers if kernel(i)>=.05 for j in (1,2,3)]
  ke=weighted(lv);pe=weighted(pv);ch=weighted([(float(y[i,0]),1.,i) for i in canon])
  pool=raw([float(y[i,0]) for i in canon]+[float(y[i,j]) for i in origins if x[i]>=-.4 and abs(x[i]-x[t])<=2 for j in (1,2,3)])
  sr=shrink(ke,pe);gg=sr if sr is not None else ke
  methods={'native_hard':raw([float(y[i,0]) for i in hard]),'canonical_hard':raw([float(y[i,0]) for i in canon]),'canonical_hard_block':ch if gate(ch) else None,'canonical_kernel':ke if gate(ke) else None,'naive_peer_pool':pool,'guarded_shrink':gg if gate(gg) else None}
  if eligible:
   scarcity['offers']+=1;scarcity['time_lt3']+=len(origins)<3;scarcity['short_life_lt3']+=len(origins)>=3 and sum(i>=birth for i in origins)<3
   scarcity['hard_lt3']+=len(hard)<3;scarcity['canonical_lt3']+=len(canon)<3;scarcity['weighted_lt3']+=not gate(ke);scarcity['peer_available']+=gate(pe);scarcity['transfer_disagrees']+=gate(ke) and gate(pe) and ke[0]*pe[0]<=0
  selected={}
  for a in arms:
   c=counts[a];c['offers']+=eligible and t<n-2;e=methods.get(a);target=False
   if a=='fixed_risk':target=bool(eligible)
   elif eligible and e is not None:
    m,se,ess,bl=e;score=(1-.005*int(not prev[a]))*(1+m-se)-1;target=score>0
    if t<n-2:
     c['predictions']+=1;c['squared_error']+=(m-y[t,0])**2;c['oracle_squared_error']+=(m-tr[t,0])**2;c['support']+=ess;c['blocks']+=bl
     if all(v is not None for v in methods.values()):c['common_error']+=(m-y[t,0])**2;c['common_count']+=1
   if t<n-2:
    c['positive']+=target;c['false_positive']+=target and tr[t,0]<=0
   selected[a]=target
  locks[t]=selected
  if t>=2:
   j=t-2
   for a,target in locks[j].items():
    turn=int(target!=prev[a]);net=(1-.005*turn)*(1+int(target)*y[j,0])-1
    wealth[a]*=1+net;prev[a]=target;counts[a]['turns']+=turn
 for a in arms:counts[a]['net']=wealth[a]-1
 return scarcity,counts
def compare(a,b):
 if isinstance(a,dict):
  ck(set(a)==set(b))
  for k in a:compare(a[k],b[k])
 elif a is None:ck(b is None)
 elif isinstance(a,(int,float,np.number)):ck(near(a,b))
 else:ck(a==b)
for seed in (7001,7019,7048):
 for name in P['worlds']:
  for n in (30,191):
   a,b=independent(seed,name,n);c,d=E.evaluate(seed,name,n)
   compare(a,c);compare(b,d)
   ck(b['cash']['net']==0 and b['cash']['turns']==0)
   ck(len({v['offers'] for v in b.values()})==1)
   if name!='partition':compare(b['native_hard'],b['canonical_hard'])
# Guard and dependency adversarial controls: three sibling rows at one origin
# count as one cluster, not three independent blocks; no local support bypass.
a,b=support([1]*9,[1]*9);ck(a==9 and b==1);ck(not gate(weighted([(1.,1.,1)]*9)))
ck(shrink((.1,.01,100,2),(.2,.01,100,8)) is None)
ck(shrink((.1,.01,8,4),(-.2,.01,100,8)) is None)
q=shrink((.1,.01,8,4),(.2,.02,100,8));ck(near(q[0],.125) and q[1]>=.02 and q[3]==4)
# Future suffix mutation: histories admit only t-3. Changing t-2 onward cannot
# change eligible prior arrays, excluding contemporaneous x used at lock.
x,tr,y=E.world(7001,'late_birth');x=x.copy();y=y.copy();t=150;recipes=np.arange(191)//8
before=E.histories(t,x,y,recipes,120)
y[t-2:]=999;x[t+1:]=999
after=E.histories(t,x,y,recipes,120)
ck(all(np.array_equal(a,b) for a,b in zip(before,after)))
# Full author aggregate replay, compare saved exact synthetic output locally.
actual=E.aggregate();expected=json.loads((R/'results.synthetic.json').read_bytes());compare(actual,expected)
# Confirm identical geometry outside intentionally artificial recipe partition.
for n in (30,191):
 for name in P['worlds']:
  r=actual['results'][f'{name}_{n}']
  if name!='partition':compare(r['arms']['native_hard'],r['arms']['canonical_hard'])
  for a,v in r['arms'].items():
   ck(v['positive']<=v['offers'] and v['false_positive']<=v['positive'] and v['predictions']<=v['offers'])
# This is a synthetic negative transfer fixture only: guard must not be
# promoted into a robust economic improvement or real market inference.
late=actual['results']['late_birth_negative_transfer_191']['arms']
ck(late['naive_peer_pool']['mean_net']<late['guarded_shrink']['mean_net'])
ck(actual['results']['late_birth_30']['arms']['guarded_shrink']['predictions']==0)
ck(actual['formal_qualification']=='NOT_EVALUATED' and actual['real_data_reads']==actual['real_orders']==0)
print(json.dumps({'status':'PASS_INDEPENDENT_E01_C_R2_SYNTHETIC_SUPPORT_ONLY','checks':nchecks,'independent_seed_world_horizon_cases':48,'aggregate_cases':16,'actual_reads':0,'actual_requests':0,'real_orders':0,'formal_qualification':'NOT_EVALUATED'}))
