import sys,time,tempfile,hashlib,copy,math
from types import SimpleNamespace
from pathlib import Path
h=Path.home();root=h/'df-fr-risk-decoupling-new-epoch60-host-20270102-source-only-r3';assert hashlib.sha256((root/'observer.py').read_bytes()).hexdigest()=='23f174d1c6876cde8c7f0444a7c640152405e601cd237d86bbc47ee4b91ebd3a';sys.path.insert(0,str(root))
import observer as a
n=0
def ck(x):
 global n
 assert x,n+1;n+=1
def rej(fn):
 try:fn()
 except (ValueError,FileNotFoundError,KeyError):ck(True)
 else:ck(False)
o=a.O;ss='d'*64;boot='SYNTHETIC';now=time.monotonic_ns()-1000000;sid=a.load_session(ss,8,10)
authority={'boot':boot,'db_identity':[5,6],'generation':7,'segment':9,'invocation':'OLD_SYNTHETIC','namespace':ss,'source':a.SOURCE,'start_ns':now-1000}
z={'open_ms':1700000040000,'received_ns':now-100,'seq':2000,'source_index':1500,'witness_ns':now-90}
c={'status':a.CUT,'relation':'HOLD_SUCCESSOR_AUTHORITY_NOT_VERIFIED','formal_qualification':'NOT_EVALUATED','boot':boot,'namespace':ss,'source_db_identity':[5,6],'cold_complete_mono_ns':now,'last_done_mono_ns':now-80,'terminal_ready_ns':now-30,'last_authority':authority,'last_exposure':z}
ep={'boot':boot,'invocation':'NEW_SYNTHETIC','start_mono_ns':now-50};b={'source':a.SOURCE};lineage={'boot':boot,'source':a.SOURCE,'namespace':ss,'new_db_identity':[5,6]}
def item(j,i=None):
 rx=time.monotonic_ns();p=1500+(-1)**(j//6)*j/10;x=z['open_ms']+(j+2)*60000
 e={'session_id':sid,'record_index':j if i is None else i,'received_mono_ns':rx,'open_ms':x,'event_ms':x+60000,'open':str(p),'high':str(p+1),'low':str(p-1),'close':str(p),'base_qty':'5','source':a.SOURCE,'prior_witness':None}
 return {'event':e,'source_index':j,'seq':2000+j,'witness':time.monotonic_ns()}
rows=[item(j) for j in range(1,51)];cut=time.monotonic_ns();snap={'rows':rows,'generation':8,'segment':10,'offset':0,'next_source_index':51}
a.geometry(c,ep,b,snap,cut,lineage);ck(rows[0]['source_index']<z['source_index'])
for key,val in [('relation','SAME_HEALTHY_SOURCE_SEPARATE_FRESH_WINDOW'),('formal_qualification','PASS'),('status','HOLD')]:rej(lambda:a.geometry(dict(c,**{key:val}),ep,b,snap,cut,lineage))
for key,val in [('boot','x'),('invocation','OLD_SYNTHETIC'),('start_mono_ns',now-80)]:rej(lambda:a.geometry(c,dict(ep,**{key:val}),b,snap,cut,lineage))
for key,val in [('namespace','x'),('new_db_identity',[5,7]),('boot','x')]:rej(lambda:a.geometry(c,ep,b,snap,cut,dict(lineage,**{key:val})))
for key,val in [('segment',9),('generation',7),('next_source_index',52)]:rej(lambda:a.geometry(c,ep,b,dict(snap,**{key:val}),cut,lineage))
for field,val in [('seq',2000),('source_index',0)]:
 rn=copy.deepcopy(rows);rn[0][field]=val;rej(lambda:a.geometry(c,ep,b,dict(snap,rows=rn),cut,lineage))
for field,val in [('open_ms',z['open_ms']),('received_mono_ns',now),('source','wrong'),('session_id','wrong')]:
 rn=copy.deepcopy(rows);rn[0]['event'][field]=val;rej(lambda:a.geometry(c,ep,b,dict(snap,rows=rn),cut,lineage))
rej(a.ProductionConsumer);rej(lambda:a.authorization(None));rej(a.actual)
orig=a.subprocess.run
try:
 for txt,rc,good in [(a.UNIT+'.service loaded active running',0,True),('df-fr-usdm-source.service loaded active running',0,True),('df-fr-resident-observer-risk-decoupling-long-20270102.service loaded active running',0,False),('',1,False)]:
  a.subprocess.run=lambda *x,**y:SimpleNamespace(stdout=txt,returncode=rc)
  if good:a.no_overlap();ck(True)
  else:rej(a.no_overlap)
finally:a.subprocess.run=orig
# exact new terminal metadata contract; synthetic only
rec=[dict(locks=75,mature=73,pending=2,status='PARTIAL_HOLD_PRESERVED',reason='SOURCE_NOT_ACTIVE'),dict(locks=131,mature=129,pending=2,status='PARTIAL_HOLD_PRESERVED',reason='SOURCE_NOT_ACTIVE')]
ct=dict(status=a.CUT,fixed_pins=60,records=rec,byte_exact_replays=206,source_metadata_rows=306,historical_relations=['SAME_HEALTHY_SOURCE_SEPARATE_FRESH_WINDOW','NEW_SOURCE_EPOCH'],successor_eligibility_relation=c['relation'],formal_qualification='NOT_EVALUATED',disjoint=True,splice=False,separate_capital=True,qualification='NOT_EVALUATED',new_requests=0,actual_orders=0)
tech=dict(status='BOUNDED_TWO_ATTEMPTS_OPERATIONAL_ONLY',records=rec,aggregate_return='NOT_COMPUTED_NO_SPLICING',qualification='NOT_EVALUATED',new_requests=0,actual_orders=0);fin={'status':'FINAL_OPERATIONAL_LIFECYCLE_ONLY_NOT_FINANCIAL','actual_orders':0}
a.lifecycle_cold_contract(ct,c,tech,fin);ck(True)
for k,v in [('byte_exact_replays',205),('historical_relations',['NEW_SOURCE_EPOCH',c['relation']]),('source_metadata_rows',305),('fixed_pins',59),('splice',True)]:rej(lambda:a.lifecycle_cold_contract(dict(ct,**{k:v}),c,tech,fin))
m=a.S.Consumer.__new__(a.S.Consumer);m.m=o.build_consumer(True);m.m.COST=m.m.strategy.COST=a.S.COST;m.m.MAX_BARS=240;m.m.MAX_POP=16
with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as dd:
 db=Path(dd)/'native.sqlite';o.init_db(db);pre,_=o.prepare_preheat(snap,cut);after=time.monotonic_ns();bind='d'*64
 for i in range(50,110):
  x=item(i+1,i);prev=o.previous(db);res=a.compute_commit(db,x,m,lambda:None,binding_sha=bind,preheat=pre if i==50 else None,arm_after=after if i==50 else None)
  ck(a.prefix(db,bind)[0]==i)
  s=res['state'];r=res['receipt']
  if i==50:
   ck(all(v['wealth']==1. and v['weights']==[0.,1.] and v['count']==0 for v in list(s['books'].values())+list(s['policies'].values())))
   ck(not s['native']['feedback'] and len(s['pending'])==1)
  old=None if prev is None else o.obj(prev[5]);rx=x['event']['received_mono_ns']
  if i>=52:
   rr=copy.deepcopy(r);rr['settlement']['origin']=i;rej(lambda:a.validate_arms(s,rr,i,rx,old))
 ck(len(s['pending'])==2 and s['native']['paired']['closed_count']==58 and a.technical_counts(db,bind)['attempts']==24)
 ck(all(v['count']==58 for v in list(s['books'].values())+list(s['policies'].values())))
 ck(a.D.summary(s)['policy_path_steps']==290)
 rej(lambda:a.prefix(db,'c'*64))
print('PASS_NEW_EPOCH60_R3_ALT_SHAPED_FIXTURE',n)
