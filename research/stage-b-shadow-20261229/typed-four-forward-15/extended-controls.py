import forward as F,consumer as C,tempfile,sqlite3,json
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
  d.executescript("PRAGMA application_id=1145459274;PRAGMA user_version=1;CREATE TABLE meta(singleton,scope,source);INSERT INTO meta VALUES(1,'SYNTHETIC','NONE');CREATE TABLE sessions(generation,state,connected_mono);INSERT INTO sessions VALUES(2,'ACTIVE',20);CREATE TABLE segments(generation,segment,state,last_index);INSERT INTO segments VALUES(2,3,'ACTIVE',0);CREATE TABLE observations(seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono);")
  d.execute('PRAGMA application_id=0x4446524a')
 def add(i,m=None):
  if m is None:m=1000+i*100
  o=60000*i;e=o+59999;v=100+(i*13)%17
  k={'s':'ZZTESTUSDT','i':'1m','x':True,'t':o,'T':e,'o':str(v),'c':str(v+((i%3)-1))}
  wire={'E':e,'k':k};env={'wire_text':json.dumps(wire),'payload':wire,'received_mono_ns':m};rc={'record_index':i,'real_orders':0,'virtual_fills':False,'decision_eligible':False}
  with sqlite3.connect(db) as d:
   d.execute('INSERT INTO observations VALUES(?,?,?,?,?,?,?,?,?,?,?)',(i,o,e,2,3,i,m,json.dumps(k),json.dumps(env),json.dumps(rc),m+10));d.execute('UPDATE segments SET last_index=?',(i,))
 for i in range(1,7):add(i)
 snap=F.snapshots(db,b,s,cut=1620);v=F.warm(snap['rows']);prior=snap['rows'][-1];st=v['state']
 w=F.persisted(p,1,v,prior,iter([1620,1630]).__next__,lambda:42)
 ck(st['reference_intervals']==0 and len(v['receipt']['decision']['targets'])==4)
 fields=0;updates=0
 for j in range(7,22):
  add(j);nxt=F.snapshots(db,b,s,snap,cut=1000+j*100+20);item=nxt['rows'][0]
  fail(lambda:F.consume(st,item,item['event']['received_mono_ns'],prior['source_index']),'LATE_DECISION_OR_REPEAT')
  v=F.consume(st,item,w,prior['source_index']);st=v['state']
  w=F.persisted(p,j-5,v,item,iter([1000+j*100+20,1000+j*100+30]).__next__,lambda:43)
  # Reopen persisted state; no historical recomputation or reference replay.
  st=F.read(p/f'decision-{j-5}.private.json')['record']['state'];ck(st==v['state'])
  prior=item;snap=nxt;updates+=len(v['receipt']['reference_updates']);fields+=v['receipt']['arithmetic_checks']
 ck(st['reference_intervals']==14 and updates==112 and fields==672)
 ck(all(z['updates']==14 for book in st['book'].values() for z in book.values()))
 ck(len(list(p.glob('decision-*.private.json')))==len(list(p.glob('commit-*.private.json')))==16)
 # Replaying prior natural bar is refused; no continuation from a terminal state authorized.
 fail(lambda:F.consume(st,prior,w,prior['source_index']),'LATE_DECISION_OR_REPEAT')
 # Epoch/deadline guard and held source controls inherited and unchanged.
 epoch={'boot':'B','pid':7,'invocation':'X','start_mono_ns':1,'fragment':'synthetic'}
 fail(lambda:F.guard(epoch,100,iter([10,100]).__next__,lambda:epoch,lambda:None),'EXPIRED')
 fail(lambda:F.guard(epoch,100,lambda:10,lambda:{**epoch,'invocation':'Y'},lambda:None),'SOURCE_PROCESS_CHANGED')
 ck(F.FUTURE_BARS==15 and F.DEADLINE_SECONDS==960)
out={'status':'PASS_SYNTHETIC_EXTENDED_FORWARD_REFERENCE_ONLY','checks':N,'future_bars':15,'decision_commits':16,'reference_intervals':14,'reference_steps':112,'faber_checks':672,'actual_source_reads':0,'new_get':0,'new_ws':0,'real_orders':0}
with open('controls-technical.json','x') as f:json.dump(out,f,sort_keys=True)
print(json.dumps(out,sort_keys=True))
