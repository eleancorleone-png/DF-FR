import sys,copy,math,os,time,tempfile,hashlib
from pathlib import Path
from fractions import Fraction as F
h=Path.home();root=h/'df-fr-risk-decoupling-20270102-source-only-r2'
sys.path.insert(0,str(root))
import consumer as c
assert hashlib.sha256((root/'consumer.py').read_bytes()).hexdigest()=='ae6f34055505ed101b6663c70a3684d61c634291a099584eca774de843ea195a'
O=c.O
K=0
def ck(ok):
 global K
 assert ok,K+1
 K+=1
def close(a,b):return math.isclose(float(a),float(b),rel_tol=1e-9,abs_tol=1e-12)
def mk(i,mode):
 rx=time.monotonic_ns()
 px=1000 + (i*3 if mode==0 else -i*3 if mode==1 else (-1)**i*(i%11))
 x=1700000040000+(i-1)*60000
 e={'session_id':'SYNTHETIC-INDEPENDENT','record_index':i,'received_mono_ns':rx,'open_ms':x,'event_ms':x+60000,'open':str(px),'high':str(px+1),'low':str(px-1),'close':str(px),'base_qty':'9','source':'SYNTHETIC-INDEPENDENT-SOURCE','prior_witness':None}
 return {'event':e,'source_index':100+i,'seq':200+i,'witness':time.monotonic_ns()}
for mode in range(3):
 m=c.Consumer();base=O.build_consumer(False);base.COST=base.strategy.COST=c.COST;base.MAX_BARS=240;base.MAX_POP=16
 with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
  db=Path(d)/'native.sqlite';O.init_db(db)
  items=[mk(i,mode) for i in range(1,51)]
  bo=O.warmup(base,items);b=O.obj(O.canon(bo['state']));o=O.warmup(m,items)
  def strip(s):
   z=copy.deepcopy(s);z.pop('warmup_source_bind',None);return z
  ck(O.canon(strip(o['state']['native']))==O.canon(strip(b)) and o['receipt']['native']==bo['receipt'])
  O.persist(db,items[-1],o['state'],o['receipt'])
  for i in range(51,80):
   x=mk(i,mode);old=O.previous(db);prev=O.obj(old[5]);e=dict(x['event']);e['prior_witness']=old[-1]
   if i==52:
    bad=copy.deepcopy(prev);bad['pending']['50']['targets']['A_economic']=0.5
    try:m.advance(bad,copy.deepcopy(e))
    except ValueError:ck(True)
    else:ck(False)
   o=O.advance_next(m,db,x);bo=base.advance(b,e);b=O.obj(O.canon(bo['state']));s,r=o['state'],o['receipt']
   ck(O.canon(strip(s['native']))==O.canon(strip(b)) and r['native']==bo['receipt'])
   dec=r['decision'];cap=max(c.CAPS,key=lambda cc:(prev['policies'][str(cc)]['wealth'],-cc)) if prev['policies']['0.0']['count'] else 0.
   ck(dec['D_cap']==cap and dec['targets']['D_evolved']==cap*dec['targets']['A_economic'])
   ck(len(dec['proposal_attempts'])==(2 if (i-50)%5==0 else 0))
   if i>=52:
    locked=prev['pending'][str(i-2)];move=F(str(r['native']['settlement']['movement']))
    ck(r['settlement']['origin']==i-2 and r['settlement']['lock_id']==locked['id'])
    for a,t in locked['targets'].items():
     p=prev['books'][a];q=s['books'][a];t=F(str(t));w=F(str(p['weights'][0]));turn=2*abs(t-w);net=(1-F(str(c.COST))*turn)*(1+t*move)-1
     ck(close(q['wealth'],F(str(p['wealth']))*(1+net)) and close(r['settlement']['results'][a]['net'],net))
     ck(close(q['peak'],max(p['peak'],q['wealth'])) and close(q['max_drawdown'],max(p['max_drawdown'],1-q['wealth']/q['peak'])))
     ck(close(q['modeled_fee'],F(str(p['modeled_fee']))+F(str(p['wealth']))*turn*F(str(c.COST))))
   O.persist(db,x,s,r)
  ck(all(z['count']==28 for z in s['books'].values()) and len(s['pending'])==2)
def hist(net,o=50,complete=True):
 return {'feedback':[{'candidate_id':'x','target':True,'net':net,'movement':net,'origin':o}],'book':{'x':{'complete':complete}}}
ck(c.rank(None,{'x':True},53,[0.,1.])[0] is None)
for w in [0.,-0.001,-0.99]:ck(c.rank(hist(w),{'x':True},53,[0.,1.])[0] is None)
ck(c.rank(hist(.001),{'x':None},53,[0.,1.])[0] is None)
ck(c.rank(hist(.001,complete=False),{'x':True},53,[0.,1.])[0] is None)
try:c.rank(hist(.001,51),{'x':True},53,[0.,1.])
except ValueError:ck(True)
else:ck(False)
ck(c.rank(hist(.0001),{'x':True},53,[0.,1.])[0] is None)
ck(c.rank(hist(.0001),{'x':True},53,[1.,0.])[0]=='x')
ck(c.rank(hist(-.0001),{'x':True},53,[1.,0.])[0]=='x')
ck(c.rank(hist(-.002),{'x':True},53,[1.,0.])[0] is None)
print('INDEPENDENT_R2_SYNTHETIC_CHECKS',K)
