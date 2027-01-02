import sys,tempfile,sqlite3,os,time,math,json,copy,threading
from pathlib import Path
R=Path.home()/'df-fr-risk-decoupling-distinct-epoch60-host-20270102-source-only-r4'
sys.path.insert(0,str(R))
import binding as B
from observer import S,O,validate_arms
checks=[]
def ck(name,v):
 assert v,name;checks.append(name)
def reject(name,f):
 try:f()
 except (ValueError,sqlite3.Error):checks.append(name)
 else:raise AssertionError(name)
NS=10**9;cn=10*NS;cut=cn+125*60*NS+20
line={'old_db_identity':[1,1],'new_db_identity':[1,2],'namespace':'b'*64,'boot':'SYNTH','source':B.SOURCE}
c={'source_db_identity':[1,1],'namespace':'a'*64,'boot':'SYNTH','last_exposure':{'open_ms':60000,'seq':1240},'cold_complete_mono_ns':NS}
epoch={'boot':'SYNTH','start_mono_ns':cn-NS};bind={'scope':B.SCOPE,'source':B.SOURCE}
ready={'generation':1,'segment':1,'first60_seq':60,'first60_open_ms':3600000,'first60_receive_ns':cn+60*60*NS,'first60_witness_ns':cn+60*60*NS+1,'readiness_cut_ns':cn+60*60*NS+2,'lease_end_ns':cn+B.SOURCE_LEASE*NS}
with tempfile.TemporaryDirectory() as t:
 p=Path(t)/'fixture.sqlite';db=sqlite3.connect(p);os.chmod(p,0o600)
 db.executescript('PRAGMA journal_mode=DELETE;PRAGMA synchronous=FULL;CREATE TABLE meta(singleton INTEGER,scope TEXT,source TEXT,capacity INTEGER);CREATE TABLE sessions(generation INTEGER,state TEXT,connected_mono INTEGER);CREATE TABLE segments(generation INTEGER,segment INTEGER,state TEXT,last_index INTEGER);CREATE TABLE observations(seq INTEGER,open_ms INTEGER,event_ms INTEGER,generation INTEGER,segment INTEGER,record_index INTEGER,received_mono INTEGER,bar BLOB,envelope BLOB,receipt BLOB,witness_mono INTEGER);CREATE TABLE probe(n INTEGER);INSERT INTO probe VALUES(0);')
 db.execute(f'PRAGMA application_id={0x4446524a}');db.execute('PRAGMA user_version=1')
 db.execute('INSERT INTO meta VALUES(1,?,?,100000)',(B.SCOPE,B.SOURCE));db.execute('INSERT INTO sessions VALUES(1,"ACTIVE",?)',(cn,));db.execute('INSERT INTO segments VALUES(1,1,"ACTIVE",125)')
 for i in range(1,126):db.execute('INSERT INTO observations VALUES(?,?,?,?,?,?,?,?,?,?,?)',(i,i*60000,i*60000+59999,1,1,i,cn+i*60*NS,b'a',b'b',b'c',cn+i*60*NS+1))
 db.commit();db.close()
 observed=[]
 def check(row,bind,g,seg,i):
  observed.append(i)
  if len(observed)==1:
   wr=sqlite3.connect(p,timeout=.15);wr.execute('UPDATE probe SET n=1');wr.commit();wr.close()
  return {'source_index':row[5],'seq':row[0],'witness':row[-1],'event':{'source':B.SOURCE,'session_id':B.session(line,g,seg),'open_ms':row[1],'received_mono_ns':row[6],'event_ms':row[2],'record_index':i}}
 snap=B.snapshot(p,bind,epoch,None,cut,None,check,lambda *_:None,ready)
 ck('immutable-payload-parse-after-close',observed==list(range(1,51)))
 ck('distinct-reset-seq-accepted',B.geometry(c,epoch,bind,snap,cut,line,ready,cn,125)==ready['lease_end_ns'])
 with sqlite3.connect(p) as db:ck('writer-commit-while-parser',db.execute('SELECT n FROM probe').fetchone()==(1,))
 before=len(observed);q=dict(ready,readiness_cut_ns=snap['rows'][0]['event']['received_mono_ns'])
 reject('fresh-cut-before-payload',lambda:B.snapshot(p,bind,epoch,None,cut,None,check,lambda *_:None,q))
 ck('no-payload-on-reject',len(observed)==before)
 reject('old-inode-rejected',lambda:B.geometry(c,epoch,bind,snap,cut,dict(line,new_db_identity=[1,1]),ready,cn,125))
 reject('old-open-highwater',lambda:B.geometry(dict(c,last_exposure={'open_ms':snap['rows'][0]['event']['open_ms']}),epoch,bind,snap,cut,line,ready,cn,125))
 reject('insufficient-runway',lambda:B.geometry(c,epoch,bind,snap,ready['lease_end_ns']-B.RUNWAY*NS+1,line,ready,cn,125))
 # A pending next tail must be handled after close, with no raw payload.
 db=sqlite3.connect(p);i=126;db.execute('INSERT INTO observations VALUES(?,?,?,?,?,?,?,?,?,?,?)',(i,i*60000,i*60000+59999,1,1,i,cn+i*60*NS,b'd',b'e',b'f',None));db.execute('UPDATE segments SET last_index=126');db.commit();db.close()
 def pending(*args):
  wr=sqlite3.connect(p,timeout=.15);wr.execute('UPDATE probe SET n=2');wr.commit();wr.close()
  return {'pending':True}
 ck('pending-no-live-lock',B.snapshot(p,bind,epoch,snap,cn+i*60*NS+20,cut,check,pending,ready)=={'pending':True})
 ck('pending-not-parsed',len(observed)==before)
 db=sqlite3.connect(p);db.execute('UPDATE observations SET witness_mono=? WHERE seq=126',(cn+i*60*NS+1,));db.commit();db.close()
 nxt=B.snapshot(p,bind,epoch,snap,cn+i*60*NS+20,cut,check,pending,ready)
 ck('one-exact-next',nxt['rows'][0]['seq']==126 and nxt['next_source_index']==127)
# Actual-shaped synthetic 60 lock/58 settle. Exact production consumer config but fictitious events.
m=S.Consumer.__new__(S.Consumer);m.m=O.build_consumer(True);m.m.COST=m.m.strategy.COST=S.COST;m.m.MAX_BARS=240;m.m.MAX_POP=16
state=None;attempts=0;locks=0;settles=0
sid='SYNTHETIC-DISTINCT-R4';base=1700000040000;prev=None
for i in range(1,110):
 rx=i*1000+100;w=rx+500;op=100+0.025*i+1.5*math.sin(i/7);cl=op+.3*math.cos(i/3)
 e={'session_id':sid,'record_index':i,'received_mono_ns':rx,'open_ms':base+i*60000,'event_ms':base+i*60000+59999,'open':str(op),'high':str(max(op,cl)+1),'low':str(min(op,cl)-1),'close':str(cl),'base_qty':'5','source':'SYNTHETIC-DISTINCT-R4','prior_witness':prev}
 prior=state;v=m.advance(prior,e);state=O.obj(O.canon(v['state']));r=O.obj(O.canon(v['receipt']));prev=w
 if i>=50:
  validate_arms(state,r,i,rx,prior);locks+=1;attempts+=len(r['decision']['proposal_attempts']);settles+=int(r['settlement'] is not None)
  if i==50:
   ck('new-capital-no-old-state',all(b['wealth']==1. and b['count']==0 for b in list(state['books'].values())+list(state['policies'].values())))
  if i==109:
   bad=copy.deepcopy(r);bad['decision']['targets']['A_economic']=1-bad['decision']['targets']['A_economic']
   reject('comparator-tamper',lambda:validate_arms(state,bad,i,rx,prior))
ck('exact60-58-2',locks==60 and settles==58 and len(state['pending'])==2)
ck('equal-route-policy-count',all(b['count']==58 for b in list(state['books'].values())+list(state['policies'].values())) and attempts==24)
print(json.dumps({'scope':'SYNTHETIC_ONLY','checks':checks,'count':len(checks),'locks':locks,'mature':settles,'pending':len(state['pending']),'shared_proposal_attempts':attempts,'route_settlements':4*settles,'policy_settlements':5*settles,'market_payload':0,'new_requests':0},sort_keys=True))
