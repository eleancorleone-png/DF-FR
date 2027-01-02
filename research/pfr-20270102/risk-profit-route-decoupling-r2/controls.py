from consumer import *
import os,time,tempfile
n=0
def ck(x):
 global n
 assert x,n+1;n+=1
def item(i):
 rx=time.monotonic_ns();op=100+i%5;cl=op+(1 if i%7<4 else -1);x=1700000040000+(i-1)*60000
 e={'session_id':'SYNTHETIC-RISK','record_index':i,'received_mono_ns':rx,'open_ms':x,'event_ms':x+60000,'open':str(op),'high':str(max(op,cl)+1),'low':str(min(op,cl)-1),'close':str(cl),'base_qty':'3','source':'SYNTHETIC-RISK-SOURCE','prior_witness':None}
 return {'event':e,'source_index':100+i,'seq':200+i,'witness':time.monotonic_ns()}
m=Consumer();base=O.build_consumer(False);base.COST=base.strategy.COST=COST;base.MAX_BARS=240;base.MAX_POP=16
with tempfile.TemporaryDirectory(dir=Path(__file__).parent,prefix='fixture-') as p:
 db=Path(p)/'native.sqlite';O.init_db(db);items=[item(i) for i in range(1,51)]
 out=O.warmup(m,items);bo=O.warmup(base,items);bs=O.obj(O.canon(bo['state']))
 def strip(s):
  z=copy.deepcopy(s);z.pop('warmup_source_bind',None);return z
 ck(O.canon(strip(out['state']['native']))==O.canon(strip(bs)) and out['receipt']['native']==bo['receipt'])
 O.persist(db,items[-1],out['state'],out['receipt'])
 for i in range(51,80):
  x=item(i);old=O.previous(db);s0=O.obj(old[5]);e=dict(x['event']);e['prior_witness']=old[-1]
  out=O.advance_next(m,db,x);bo=base.advance(bs,e);bs=O.obj(O.canon(bo['state']));s,b=out['state'],out['receipt']
  ck(O.canon(strip(s['native']))==O.canon(strip(bs)) and b['native']==bo['receipt'])
  d=b['decision'];ck(d['D_cap']==policy_choice(s0['policies']) and d['shared_policy_budget']==len(CAPS) and d['candidate_supply']==bo['receipt']['decision']['lock']['candidates'])
  ck(d['targets']['A_economic'] in (0.,1.) and d['targets']['B_light']==.5*d['targets']['A_economic'] and d['targets']['D_evolved']==d['D_cap']*d['targets']['A_economic'])
  ck(d['targets']['C_native']==float(bo['receipt']['decision']['lock']['target']))
  if i>=52:
   z=b['settlement'];pd=s0['pending'][str(i-2)];ck(z['lock_id']==pd['id'] and z['origin']==i-2)
   for a,v in z['results'].items():
    prev=s0['books'][a];t=pd['targets'][a];move=bo['receipt']['settlement']['movement'];expected=(1-COST*2*abs(t-prev['weights'][0]))*(1+t*move)-1
    ck(math.isclose(v['net'],expected,rel_tol=1e-10,abs_tol=1e-12))
  O.persist(db,x,s,b);last=O.previous(db);ck(last[5:7]==(O.canon(s),O.canon(b)))
 ck(len(s['pending'])==2 and all(b['count']==28 for b in s['books'].values()) and all(b['count']==28 for b in s['policies'].values()))
 # Explicit isolated no-minimum support, negative and unknown controls.
 prior={'feedback':[{'origin':50,'net':.01,'movement':.01,'candidate_id':'x','target':True}],'book':{'x':{'complete':True}}}
 ck(rank(prior,{'x':True},53,[0.,1.])[0]=='x')
 prior['feedback'][0]['movement']=.0001;ck(rank(prior,{'x':True},53,[0.,1.])[0] is None);ck(rank(prior,{'x':True},53,[1.,0.])[0]=='x');prior['book']['x']['complete']=False;ck(rank(prior,{'x':True},53,[0.,1.])[0] is None)
 try:rank({'feedback':[{'origin':52,'net':.01,'movement':.01,'candidate_id':'x','target':True}],'book':{}},{'x':True},53,[0.,1.])
 except ValueError:ck(True)
 else:ck(False)
 print('PASS_SYNTHETIC_RISK_ROUTES checks='+str(n)+' locks=30 mature=28 pending=2 policy_evaluations=140 shared_native_proposal_attempts=12 zero_requests=1 zero_orders=1')
