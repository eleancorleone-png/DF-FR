import consumer_decimal as c,json,time,resource,sys
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D,localcontext,ROUND_HALF_EVEN
from hashlib import sha256
N=512;SHORT=24
def px(kind,i):
 if kind=='flat':return '1','1'
 if kind=='threshold':
  # Exact 40-decimal perturbations around 1, including exact zero.
  def dd(v):return str(v//10**40)+'.'+str(v%10**40).zfill(40)
  a=10**40+((i*7)%7-3);b=10**40+((i*5)%11-5)
  return dd(a),dd(b)
 if kind=='wide':
  a='1' if i%2==0 else '1000000'; b='1000000' if i%2==0 else '1'
  return a,b
 raise ValueError
def truth(a,f):
 if a[0]=='term':return a[2] if a[1]=='b' else D(0) if a[2]=='0' else f[a[2]]
 v=[truth(x,f) for x in a[1:]]
 return v[0]>v[1] if a[0]=='gt' else v[0]<v[1] if a[0]=='lt' else v[0] and v[1]
def independent_targets(e,rows):
 close=D(e[-1]['close'])
 with localcontext() as ctx:
  ctx.prec=100
  f={'body':close-D(e[-1]['open']),'delta1':close-D(e[-2]['close']),'delta5':close-D(e[-6]['close'])}
  return {r['native_candidate_id']:D('0.25') if truth(r['ast'],f) else D(0) for r in rows}
def arm(kind):
 start=time.monotonic();s=None;events=[];ds=[];n=0;exact_checks=long_checks=0;max_rel=D(0);max_weight=D(0);max_state_bytes=0
 seeds=c.candidates();ids=[r['native_candidate_id'] for r in seeds]
 approx={(id,fee):[D(0),D(1)] for id in ids for fee in c.FEES}
 exact={(id,fee):[F(0),F(1)] for id in ids for fee in c.FEES}
 for i in range(N):
  op,cl=px(kind,i);t=120000+i*60000
  ev={'session_id':'SYNTHETIC-PRECISION-'+kind,'record_index':i+1,'received_mono_ns':100+i*100,'open_ms':t,'event_ms':t+60000,'open':op,'close':cl}
  result=c.advance(s,ev);s=result['state'];rec=result['receipt'];events.append(ev);n+=rec['arithmetic_checks']
  if i>=5:ds.append(independent_targets(events[-6:],seeds))
  if i<7:
   assert not rec['reference_updates'];continue
  assert len(rec['reference_updates'])==24
  j=i-7
  with localcontext() as ctx:
   ctx.prec=100;ctx.rounding=ROUND_HALF_EVEN
   q=D(cl)/D(events[-2]['close']);bound=(D(1)+D('1e-37'))**D(j+1)-1+D('1e-90')
   for a in rec['reference_updates']:
    id,fee=a['candidate_id'],a['fee'];w=ds[j][id];r=D(0) if fee=='0' else D('.0025')
    p,v=approx[id,fee];gross=1-w+w*q;factor=(1-r*2*abs(w-p))*gross
    oracle_risk=w*q/gross;oracle_wealth=v*factor;approx[id,fee]=[oracle_risk,oracle_wealth]
    aw=D(a['weights'][0]);wv=D(a['wealth']);rel=abs(wv/oracle_wealth-1);err=abs(aw-oracle_risk)
    assert D(a['target'])==w and err<=D('6e-41')+D('1e-90') and rel<=bound
    max_rel=max(max_rel,rel);max_weight=max(max_weight,err);long_checks+=3
    if i<SHORT:
     p,v=exact[id,fee];wf=F(w);qf=F(D(cl))/F(D(events[-2]['close']));rf=F(r);g=1-wf+wf*qf;t=2*abs(wf-p)
     p2=wf*qf/g;v2=v*(1-rf*t)*g;exact[id,fee]=[p2,v2]
     assert abs(F(aw)-p2)<F(6,10**41) and abs(F(wv)/v2-1)<=F(bound);exact_checks+=2
  if i in (SHORT-1,N-1):max_state_bytes=max(max_state_bytes,len(json.dumps(s,separators=(',',':'))))
 assert s['reference_intervals']==N-7 and len(s['window'])==6
 return {'path':kind,'events':N,'short_exact_events':SHORT,'intervals':s['reference_intervals'],'faber_checks':n,'exact_checks':exact_checks,'long_checks':long_checks,'max_relative_wealth_error':str(max_rel),'max_absolute_weight_error':str(max_weight),'state_bytes':max_state_bytes,'elapsed_seconds':time.monotonic()-start}
arms=[arm(k) for k in ('flat','threshold','wide')]
out={'status':'PASS_SCOPED_SYNTHETIC_DECIMAL_STATE_PRECISION','arms':arms,'fee_arms':2,'candidates':12,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'source_requests':0,'real_orders':0,'actual_market':False}
p=Path('precision-controls.json')
with p.open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out))
