import sys,time,tempfile,hashlib,copy,math
from pathlib import Path
h=Path.home();root=h/'df-fr-risk-decoupling-long-host-20270102-source-only-r1';assert hashlib.sha256((root/'observer.py').read_bytes()).hexdigest()=='d593b3ebafb21dd4b684d2c74c69a98cb41c7bdfa17603145c72b6f96d3fe90f';sys.path.insert(0,str(root))
import observer as a
n=0
def ck(x):
 global n
 assert x,n+1;n+=1
def rej(fn):
 try:fn()
 except (ValueError,FileNotFoundError):ck(True)
 else:ck(False)
o=a.O;ss='b'*64;boot='SYNTHETIC';now=time.monotonic_ns()-1000000;sid=a.load_session(ss,3,6)
authority={'boot':boot,'db_identity':[2,3],'generation':3,'segment':6,'invocation':'SYNTHETIC','namespace':ss,'source':a.SOURCE,'start_ns':now-100}
z={'open_ms':1700000040000,'received_ns':now-50,'seq':200,'source_index':150,'witness_ns':now-40}
c={'status':a.CUT,'relation':'SAME_HEALTHY_SOURCE_SEPARATE_FRESH_WINDOW','formal_qualification':'NOT_EVALUATED','boot':boot,'namespace':ss,'source_db_identity':[2,3],'cold_complete_mono_ns':now,'last_done_mono_ns':now-30,'terminal_ready_ns':now-20,'last_authority':authority,'last_exposure':z}
ep={'boot':boot,'invocation':'SYNTHETIC','start_mono_ns':now-100};b={'source':a.SOURCE};lineage={'boot':boot,'source':a.SOURCE,'namespace':ss,'new_db_identity':[2,3]}
def item(j,i=None):
 rx=time.monotonic_ns();p=1000+(-1)**j*j/20;x=z['open_ms']+j*60000
 e={'session_id':sid,'record_index':j if i is None else i,'received_mono_ns':rx,'open_ms':x,'event_ms':x+60000,'open':str(p),'high':str(p+1),'low':str(p-1),'close':str(p),'base_qty':'5','source':a.SOURCE,'prior_witness':None}
 return {'event':e,'source_index':150+j,'seq':200+j,'witness':time.monotonic_ns()}
rows=[item(j) for j in range(1,51)];cut=time.monotonic_ns();snap={'rows':rows,'generation':3,'segment':6,'offset':150,'next_source_index':201}
a.geometry(c,ep,b,snap,cut,lineage);ck(True)
for key,val in [('relation','NEW_SOURCE_EPOCH'),('formal_qualification','PASS'),('status','HOLD')]:rej(lambda:a.geometry(dict(c,**{key:val}),ep,b,snap,cut,lineage))
for key,val in [('boot','x'),('invocation','x'),('start_mono_ns',now-99)]:rej(lambda:a.geometry(c,dict(ep,**{key:val}),b,snap,cut,lineage))
rej(lambda:a.geometry(c,ep,b,dict(snap,segment=7),cut,lineage))
rej(a.ProductionConsumer);rej(lambda:a.authorization(None));rej(a.actual)
m=a.S.Consumer.__new__(a.S.Consumer);m.m=o.build_consumer(True);m.m.COST=m.m.strategy.COST=a.S.COST;m.m.MAX_BARS=240;m.m.MAX_POP=16
with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as dd:
 db=Path(dd)/'native.sqlite';o.init_db(db);pre,_=o.prepare_preheat(snap,cut);after=time.monotonic_ns();bind='b'*64
 for i in range(50,80):
  x=item(i+1,i);prev=o.previous(db);res=a.compute_commit(db,x,m,lambda:None,binding_sha=bind,preheat=pre if i==50 else None,arm_after=after if i==50 else None)
  ck(a.prefix(db,bind)[0]==i)
  s=res['state'];r=res['receipt'];old=None if prev is None else o.obj(prev[5]);rx=x['event']['received_mono_ns']
  for key in ['D_cap','shared_policy_budget']:
   rr=copy.deepcopy(r);rr['decision'][key]=-7;rej(lambda:a.validate_arms(s,rr,i,rx,old))
  if i>=52:
   rr=copy.deepcopy(r);rr['settlement']['origin']=i;rej(lambda:a.validate_arms(s,rr,i,rx,old))
 ck(len(s['pending'])==2 and s['native']['paired']['closed_count']==28 and a.technical_counts(db,bind)['attempts']==12)
 rej(lambda:a.prefix(db,'c'*64))
print('PASS_HOST_ALT_SHAPED_FIXTURE',n)
