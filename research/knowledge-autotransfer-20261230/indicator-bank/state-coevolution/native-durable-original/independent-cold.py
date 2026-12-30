import sys,os,sqlite3,json,hashlib,stat,ast,random,subprocess
from pathlib import Path
A=Path('/home/northstarlab/df-fr-online-durable-20261230-private')
R=Path(__file__).resolve().parent
sys.path.insert(0,str(A));sys.path.insert(0,str(A/'candidate/src'))
import checkpoint as c
from df_fr_runtime import task_store,worker
from df_fr_runtime.online_checkpoint import obj,parse_obj,verified_receipt,parent
n=0
def verify(v):
 global n
 assert v,n
 n+=1
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
P=A/'candidate/src/df_fr_runtime'; F=P/'online_fixture'
m=json.loads((A/'source-map.json').read_text())
for fn,v in c.FILES.items():
 verify(h(A/fn)==v);verify(h(F/fn)==v)
for fn,v in m['modified'].items():verify(h(P/fn)==v)
verify(h(P/'online_checkpoint.py')==m['wrapper'])
verify(h(F/'checkpoint.py')==m['checkpoint']==h(A/'checkpoint.py'))
verify(h(F/'checkpoint-oracles.json')==m['oracles']==h(A/'checkpoint-oracles.json'))
d=A/'online-task.sqlite'
verify(stat.S_IMODE(d.stat().st_mode)==0o600)
verify(subprocess.check_output(['findmnt','-no','FSTYPE','-T',str(d)],text=True).strip()=='ext4')
oldhash=h(d)
oracles=json.loads((A/'checkpoint-oracles.json').read_text())
tech=json.loads((A/'technical.json').read_text())
verify(len(oracles)==19)
data={}
with sqlite3.connect(d.as_uri()+'?mode=ro',uri=True) as db:
 db.execute('PRAGMA query_only=ON')
 verify(db.execute('PRAGMA integrity_check').fetchone()==('ok',))
 verify(db.execute('PRAGMA foreign_key_check').fetchall()==[])
 verify(db.execute('PRAGMA journal_mode').fetchone()==('delete',))
 for tbl in ('tasks','receipts','fixture_worker_claims'):verify(db.execute('SELECT count(*) FROM '+tbl).fetchone()==(19,))
 for k,sh,payload,state,raw,rsh,g,w,cs in db.execute('SELECT task_key,spec_sha,payload,state,result,result_sha,generation,worker_id,claim_state FROM tasks JOIN receipts USING(task_key) JOIN fixture_worker_claims USING(task_key)'):
  p=json.loads(payload); r=json.loads(raw); z=r['result'];i=z['step'];s=parse_obj(p)
  verify(i not in data);data[i]=z
  verify(canonical(p)==payload and canonical(r)==raw)
  verify(digest(p)==sh==s.spec_sha256 and digest(r)==rsh)
  verify(k==digest([p['experiment_id'],'B',p['run_id']])==task_store.task_key(s))
  verify(p==obj(i) and r['result_sha256']==digest(z)==oracles[i]==tech['steps'][i]['result_sha256'])
  verify(verified_receipt(s,r))
  verify(state==cs=='COMPLETED' if False else state=='COMPLETED' and cs=='COMMITTED')
  verify((g,w)==((2,'recovery-generation2') if i==10 else (1,'online-step')))
  verify(r['decision_eligible'] is False and r['real_execution_authorized'] is False and r['real_orders']==0)
  verify(z['receipt']['binding']['venue']=='SYNTHETIC' and len(z['receipt']['rows'])==64+i)
  verify(all(x['closed'] is True for x in z['receipt']['rows']))
  verify(len({k for k,v in z['population']})==len(z['population']))
  for k,v in z['population']:verify(k==v['id'] and v['accepted'] is True)
  rng=random.Random();rng.setstate(c.tupleize(z['rng']));verify(canonical(rng.getstate())==canonical(z['rng']))
  verify(parent(db,s)==(None if i==0 else json.loads(db.execute('SELECT result FROM receipts WHERE task_key=?',(task_store.task_key(parse_obj(obj(i-1))),)).fetchone()[0])['result']))
 for i in range(1,19):
  a,b=data[i-1],data[i]
  verify(b['receipt']['rows'][:-1]==a['receipt']['rows'] and b['receipt']['binding']==a['receipt']['binding'])
  verify(b['population'][:len(a['population'])]==a['population'])
  verify(b['route']['history'][:len(a['route']['history'])]==a['route']['history'])
  verify(b['generations'][:len(a['generations'])]==a['generations'])
  verify(b['lifecycle'][:len(a['lifecycle'])]==a['lifecycle'])
  verify(b['route']['last_op_mono']>a['route']['last_op_mono'])
 # independent selected cold restoration/deterministic replay, no live DB writes
 b=c.bundle()
 for i in (10,12,18):
  _,actual=c.advance(b,i,data[i-1])
  verify(canonical(actual)==canonical(data[i]))
 z=data[18]
 verify((z['route']['last_locked']-62,z['route']['last_settled']-62,len(z['route']['history']),len(z['population']),len(z['pending']))==(17,17,76,8,0))
verify(h(d)==oldhash)
out={'status':'PASS_FIXED_SYNTHETIC_DISK_CHAIN_READONLY','checks':n,'counts':[19,19,19],'recomputed_steps':[10,12,18],'step10_generation':2,'crash_exit':'AUTHOR_DRIVER_REPORT_NOT_INDEPENDENTLY_REPLAYED','db_unchanged':True,'final':[17,17,76,8,0],'power_loss':'NOT_TESTED','live_source':'HOLD','network_requests':0,'real_orders':0}
with (R/'cold-receipt.json').open('x') as f: json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(out,sort_keys=True))
