import forward as F,consumer as C,tempfile,sqlite3,json,os
from pathlib import Path
N=0
def ck(x):
 global N;assert x;N+=1
def fail(fn,msg):
 try:fn()
 except ValueError as e:ck(str(e)==msg)
 else:raise AssertionError(msg)
b={'scope':'SYNTHETIC','source':'NONE','identity':{'symbol':'ZZTESTUSDT'}}
s={'start_mono_ns':10,'pid':1,'boot':'SYNTH'}
with tempfile.TemporaryDirectory() as t:
 p=Path(t);db=p/'source.sqlite'
 with sqlite3.connect(db) as d:
  d.executescript("PRAGMA application_id=1145459274;CREATE TABLE meta(singleton,scope,source);INSERT INTO meta VALUES(1,'SYNTHETIC','NONE');CREATE TABLE sessions(generation,state,connected_mono);INSERT INTO sessions VALUES(2,'ACTIVE',20);CREATE TABLE segments(generation,segment,state,last_index);INSERT INTO segments VALUES(2,3,'ACTIVE',0);CREATE TABLE observations(seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono);")
  d.execute('PRAGMA application_id=0x4446524a');d.execute('PRAGMA user_version=1')
 def add(i,m=None,w=True):
  if m is None:m=1000+i*100
  o=60000*i;e=o+59999
  k={'s':'ZZTESTUSDT','i':'1m','x':True,'t':o,'T':e,'o':str(100+i),'c':str(101+i)}
  wire={'E':e,'k':k};env={'wire_text':json.dumps(wire),'payload':wire,'received_mono_ns':m};rc={'record_index':i,'real_orders':0,'virtual_fills':False,'decision_eligible':False}
  with sqlite3.connect(db) as d:
   d.execute('INSERT INTO observations VALUES(?,?,?,?,?,?,?,?,?,?,?)',(i,o,e,2,3,i,m,json.dumps(k),json.dumps(env),json.dumps(rc),m+10 if w else None));d.execute('UPDATE segments SET last_index=?',(i,))
 for i in range(1,6):add(i)
 fail(lambda:F.snapshots(db,b,s),'IMMATURE_6')
 add(6)
 snap=F.snapshots(db,b,s);ck(len(snap['rows'])==6)
 v=F.warm(snap['rows']);ck(len(v['receipt']['decision']['targets'])==4 and not v['receipt']['reference_updates'])
 w=F.persisted(p,1,v,snap['rows'][-1],iter([1620,1630]).__next__,lambda:42);ck(w==1630)
 ck(F.snapshots(db,b,s,snap) is None)
 add(7,w=False)
 fail(lambda:F.snapshots(db,b,s,snap),'ACTIVE_GENERATION_WITNESS_HOLD')
 with sqlite3.connect(db) as d:d.execute('UPDATE observations SET witness_mono=1710 WHERE record_index=7')
 nxt=F.snapshots(db,b,s,snap);item=nxt['rows'][0]
 fail(lambda:F.consume(v['state'],item,1700,6),'LATE_DECISION_OR_REPEAT')
 fail(lambda:F.consume(v['state'],item,1630,5),'LATE_DECISION_OR_REPEAT')
 v2=F.consume(v['state'],item,w,6);ck(not v2['receipt']['reference_updates'])
 w2=F.persisted(p,2,v2,item,iter([1720,1730]).__next__,lambda:43);ck(w2==1730)
 add(8)
 nxt2=F.snapshots(db,b,s,nxt);item2=nxt2['rows'][0];v3=F.consume(v2['state'],item2,w2,7)
 ck(v3['state']['reference_intervals']==1 and len(v3['receipt']['reference_updates'])==8 and v3['receipt']['arithmetic_checks']==48)
 F.persisted(p,3,v3,item2,iter([1820,1830]).__next__,lambda:44)
 ck(len(list(p.glob('commit-*.private.json')))==3)
 with sqlite3.connect(db) as d:d.execute("INSERT INTO sessions VALUES(1,'HOLD',1)")
 fail(lambda:F.snapshots(db,b,s,nxt2),'HISTORICAL_HOLD')
 with sqlite3.connect(db) as d:d.execute("DELETE FROM sessions WHERE generation=1");d.execute("UPDATE observations SET witness_mono=NULL WHERE record_index=2")
 fail(lambda:F.snapshots(db,b,s,nxt2),'ACTIVE_GENERATION_WITNESS_HOLD')
 with sqlite3.connect(db) as d:d.execute("UPDATE observations SET witness_mono=1210 WHERE record_index=2")
 add(9);fail(lambda:F.snapshots(db,b,s,nxt),'SOURCE_ADVANCED_BEYOND_NEXT')
 with sqlite3.connect(db) as d:d.execute("UPDATE segments SET state='GAP'")
 fail(lambda:F.snapshots(db,b,s,nxt2),'SOURCE_SESSION')
 with sqlite3.connect(db) as d:d.execute("UPDATE segments SET state='ACTIVE',segment=4")
 fail(lambda:F.snapshots(db,b,s,nxt2),'ACTIVE_SEGMENT_INCOMPLETE')
 # Existing price guard and numeric domain, native four identities and exact Faber proof.
 ck(len(C.candidates())==4)
 fail(lambda:C.price('1e-200'),'PILOT_PRICE_DOMAIN')
 # Test new holds using safe synthetic state only, no live DB or real service calls.
with tempfile.TemporaryDirectory() as t:
 p=Path(t);F.source_unheld(p);ck(True)
 (p/'permanent-hold.json').write_text('{}');fail(lambda:F.source_unheld(p),'SOURCE_HOLD')
epoch={'boot':'B','pid':7,'invocation':'X','start_mono_ns':1,'fragment':'synthetic'}
F.guard(epoch,100,lambda:10,lambda:epoch,lambda:None);ck(True)
fail(lambda:F.guard(epoch,100,lambda:100,lambda:epoch,lambda:None),'EXPIRED')
fail(lambda:F.guard(epoch,100,iter([10,100]).__next__,lambda:epoch,lambda:None),'EXPIRED')
fail(lambda:F.guard(epoch,100,lambda:10,lambda:{**epoch,'invocation':'Y'},lambda:None),'SOURCE_PROCESS_CHANGED')
# Post-fsync guard runs before any commit witness is produced.
with tempfile.TemporaryDirectory() as t:
 p=Path(t);checks=iter([None,'EXPIRED'])
 def g():
  if next(checks):raise ValueError('EXPIRED')
 fail(lambda:F.persisted(p,1,{'synthetic':True},{'witness':10,'source_index':1},lambda:20,lambda:42,g),'EXPIRED')
 ck((p/'decision-1.private.json').exists() and not (p/'commit-1.private.json').exists())
out={'status':'PASS_R1_SYNTHETIC_EPOCH_WITNESS_DEADLINE_CONTRACT','checks':N,'candidate_count':4,'reference_steps':8,'faber_checks':48,'actual_source_db_reads':0,'new_get':0,'new_ws':0,'real_orders':0,'economic_scoring_real':False}
with open('delta-technical.json','x') as f:json.dump(out,f,sort_keys=True)
print(json.dumps(out,sort_keys=True))
