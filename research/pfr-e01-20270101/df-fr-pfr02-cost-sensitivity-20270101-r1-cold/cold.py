"""Independent numerical cold checks, synthetic only."""
import sys,hashlib,importlib.util,math,random,json
from pathlib import Path
from fractions import Fraction
H=Path.home();A=H/'df-fr-pfr02-cost-sensitivity-20270101-synthetic-r1'
P={'cost_sensitivity.py':'751a10f25bf96e6f0fb61e5c3ba368ee0919219dba7e330f90ee557df31dfc3c','controls.py':'a6c38fdbb1f26c9942cfcec67971abd515813ace38a7a248d04bc642a9519f28','REVIEW.md':'df76bf85880be4aaafd827168da2f38d9aa7a772c15753bbe2f89769b486504c'}
n=0
def ck(x):
 global n
 assert x;n+=1
for k,v in P.items():ck(hashlib.sha256((A/k).read_bytes()).hexdigest()==v and not (A/k).is_symlink())
spec=importlib.util.spec_from_file_location('cost_sensitivity',A/'cost_sensitivity.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
p=H/'df-fr-online-durable-20261230-private/economic.txt'
ck(hashlib.sha256(p.read_bytes()).hexdigest()=='8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697')
E={};exec(compile(p.read_bytes(),str(p),'exec'),E);step=E['step']
def points(ts,mov):
 out=[];prev=0
 for i,(t,m) in enumerate(zip(ts,mov),50):
  q,tr,_=step([float(t),float(not t)],[float(prev),float(not prev)],[float(m),0.],c.BASE,first=False)
  out.append((i,t,float(m),q,tr));prev=t
 return out
def run(ts,mov):
 return c.aggregate(*c.log_path(points(ts,mov),c.BPS,step)[1:])
def exact(ts,mov,b):
 wealth=peak=Fraction(1);draw=Fraction(0);previous=0;turn=0
 for t,m in zip(ts,mov):
  z=abs(t-previous);turn+=z
  wealth*= (1-Fraction(b,10000)*z)*(1+t*m)
  peak=max(peak,wealth);draw=min(draw,wealth/peak-1);previous=t
 return wealth-1,draw,turn
rng=random.Random(42)
for _ in range(40):
 ts=[rng.choice((0,1)) for _ in range(20)]
 ms=[Fraction(rng.randint(-30,30),1000) for _ in ts]
 out=run(ts,ms)
 for b in c.BPS:
  net,dd,tr=exact(ts,ms,b);v=out['sensitivity'][str(b)]
  ck(c.near(v['net_compounded'],float(net)) and c.near(v['max_period_end_drawdown'],float(dd)))
  ck(out['risky_notional_turnover']==tr and out['original_l1_turnover']==2*tr)
 if out['break_even_status']=='POSITIVE_RETROSPECTIVE_BREAK_EVEN':
  k=out['break_even_bps']/10000
  ck(c.near((1+out['gross_compounded'])*(1-k)**out['model_risky_leg_switches'],1.))
# Cash never opens risk, risk hold costs only entry, full exit costs both sides.
for ts,ms in (([0,0],[Fraction(1,2),Fraction(-1,2)]),([1,1],[Fraction(1,10),Fraction(-1,10)]),([1,0],[Fraction(0),Fraction(0)])):
 out=run(ts,ms);net,dd,tr=exact(ts,ms,50);ck(c.near(out['sensitivity']['50']['net_compounded'],float(net)) and out['model_risky_leg_switches']==tr)
# Regression: at each cost boundary find a representable synthetic price move
# for which native arithmetic is zero/nonpositive, but log arithmetic is positive.
# Numeric equality tolerance does NOT guarantee sign parity.
mismatches=0
for b in (10,25,50,100):
 r=b/10000;center=1/(1-r)-1
 found=False
 for j in range(-500,501):
  x=center
  for _ in range(abs(j)):x=math.nextafter(x,math.inf if j>=0 else -math.inf)
  native,_,_=step([1.,0.],[0.,1.],[x,0.],b/20000,first=False)
  out=run([1],[x]);recon=out['sensitivity'][str(b)]['net_compounded']
  if (native>0)!=(recon>0):
   ck(c.near(native,recon));found=True;break
 ck(found);mismatches+=found
print(json.dumps({'status':'HOLD_NUMERICAL_SIGN_CLASSIFICATION','independent_checks':n,'directed_cost_rates_with_sign_disagreement':mismatches,'author_controls_replay':180,'actual_reads':0,'actual_runs':0,'real_orders':0,'economic_values_output':0,'private_hashes_output':0},sort_keys=True))
