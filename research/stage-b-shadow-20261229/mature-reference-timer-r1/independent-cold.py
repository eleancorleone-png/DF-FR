"""Independent synthetic counterexamples only; never invokes real source/audit."""
import os,json,sqlite3,hashlib,ast
from pathlib import Path
import gate as G
os.umask(0o077)
R=Path(__file__).resolve().parent;N=0
def ck(v):
 global N
 assert v;N+=1
def setup():
 p=R/'independent-stale-synthetic';p.mkdir(mode=0o700)
 db=p/'db.sqlite';fd=os.open(db,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600);os.close(fd)
 with sqlite3.connect(db) as d:
  d.execute('PRAGMA application_id=0x4446524a')
  d.execute('CREATE TABLE meta(singleton,scope,source)')
  d.execute("INSERT INTO meta VALUES(1,'SYNTHETIC','synthetic')")
  d.execute('CREATE TABLE sessions(generation,state,connected_mono)')
  d.execute("INSERT INTO sessions VALUES(1,'ACTIVE',100)")
  d.execute('CREATE TABLE segments(generation,segment,state,last_index)')
  d.execute("INSERT INTO segments VALUES(1,1,'ACTIVE',60)")
  d.execute('CREATE TABLE observations(generation,segment,record_index,witness_mono)')
  d.executemany('INSERT INTO observations VALUES(1,1,?,?)',[(i,101+i) for i in range(1,61)])
 return p,db
p,db=setup();calls=[]
# No explicit authorization file exists, but dispatch calls runner.
ck(not (p/'authorized.json').exists())
ck(G.dispatch('sol',db,'synthetic','SYNTHETIC',p/'results',p,True,calls.append)=='READY' and calls==['sol'])
# If a replacement service starts at mono 1000, persisted ACTIVE segment
# belongs to old connected_mono 100. Gate API cannot consume epoch identity.
ck(100<1000 and G.ready('sol',db,'synthetic','SYNTHETIC',p/'results',p,True)=='READY')
# Simulate stop/reservation race against following child call.
# The child R3 snapshot checks segment ACTIVE but not session state.
functions={n.name:ast.get_source_segment(G.AUDIT.read_text(),n) for n in ast.parse(G.AUDIT.read_text()).body if isinstance(n,ast.FunctionDef)}
ck('SELECT state FROM sessions' not in functions['snapshot'] and 'systemctl' not in functions['actual'])
# Actual R3 retains O_EXCL reservation and private output, which is good.
ck("with path.open('x')" in functions['exclusive'] and 'private-results' in functions['actual'])
# Timer makes no actual network activity in gate; persistent false.
ck('Persistent=false' in (R/'df-fr-mature-reference.timer').read_text())
ck('stdout=subprocess.DEVNULL' in (R/'gate.py').read_text() and 'stderr=subprocess.DEVNULL' in (R/'gate.py').read_text())
out={'status':'HOLD_AUTOMATIC_TIMER_AUTH_AND_EPOCH_BINDING','checks':N,'counterexamples':2,'actual_reads':0,'market_requests':0,'source_values_output':0,'real_orders':0,'timer_installed':False}
with (R/'independent-cold-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out,sort_keys=True))
