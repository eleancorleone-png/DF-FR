"""One independent mark/index/indicative-rate source-only collector. No account endpoints."""
import os,sys,stat,json,time,ssl,hashlib,sqlite3,shutil,importlib.util
from decimal import Decimal
from contextlib import contextmanager
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
OLD=Path('/home/northstarlab/df-fr-usdm-arrival-synthetic-20261229-private/usdm-service-r1/service.py')
OLD_PIN='e71aea697d4e575a37273b9abf8add0389e4c28e720659a56dbf0bb5efcd4f47'
assert hashlib.sha256(OLD.read_bytes()).hexdigest()==OLD_PIN
s=importlib.util.spec_from_file_location('old_service_guard',OLD);G=importlib.util.module_from_spec(s);s.loader.exec_module(G)
TRANSPORT=Path('/home/northstarlab/df-fr-shared-transport-r2-20261229-private/transport_r2.py')
TRANSPORT_PIN='d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3'
assert hashlib.sha256(TRANSPORT.read_bytes()).hexdigest()==TRANSPORT_PIN
t=importlib.util.spec_from_file_location('fixed_shared_transport_r2',TRANSPORT);T=importlib.util.module_from_spec(t);t.loader.exec_module(T)
PRIOR=Path('/home/northstarlab/df-fr-usdm-mark-field-service-20261229-private')
TRANSIENT=T.TRANSIENT|{'NORMAL_CONNECTION_ROTATION'}
PERMANENT=G.PERMANENT|T.PERMANENT
def persist_permanent(root,reason):
 need(reason in PERMANENT,'PERMANENT_CATEGORY')
 if not (root/'permanent-hold.json').exists():G.marker(root,'permanent-hold.json',{'status':'PERMANENT_HOLD_NO_AUTOMATIC_START','reason':reason,'market_values_output':0,'economic_values_output':0})
 return G.EXIT_PERMANENT
SOURCE='wss://fstream.binance.com/market/ws/solusdt@markPrice'
LIVE='USDM_MARK_SOURCE_ONLY_R2';SYNTH='SYNTHETIC_CONTROL'
APP=0x44464D4B;VERSION=1;CAP=250000;RESERVE=2*1024**3
FIELD='MARK_INDEX_INDICATIVE_FUNDING';GAP_MS=9000
def need(v,tag):
 if not v:raise ValueError(tag)
def pri(root):
 need(root.resolve().is_relative_to(ROOT) and root.is_dir() and not root.is_symlink() and stat.S_IMODE(root.stat().st_mode)==0o700,'PRIVATE_ROOT')
def decimal(x,positive=False):
 need(type(x) is str and 0<len(x)<=48,'NUMBER_TEXT')
 try:d=Decimal(x)
 except Exception:raise ValueError('NUMBER_TEXT') from None
 need(d.is_finite() and abs(d)<=10**12 and (not positive or d>0),'NUMBER_DOMAIN')
 return d
def parse(wire):
 need(type(wire) is str and 0<len(wire.encode())<=4096,'WIRE_SIZE')
 d=G.D.safe_json(wire)
 required={'e','E','s','p','i','r','T','st'}
 need(type(d) is dict and required<=set(d)<=required|{'P','ap'},'FIELDS')
 need(d['e']=='markPriceUpdate' and d['s']=='SOLUSDT' and type(d['st']) is int and d['st']==1,'PRODUCT')
 need(type(d['E']) is int and 10**12<=d['E']<10**13 and type(d['T']) is int and 0<=d['T']<10**13,'CLOCK')
 decimal(d['p'],True);decimal(d['i'],True);need(abs(decimal(d['r']))<1,'RATE_RANGE')
 for k in ('P','ap'):
  if k in d:need(decimal(d[k])>=0,'OPTIONAL_PRICE')
 return d
def canonical(d):return json.dumps(d,sort_keys=True,separators=(',',':'),allow_nan=False)
@contextmanager
def connect(root,scope,create=False):
 pri(root);p=root/'events.sqlite'
 if create:
  fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_RDWR|os.O_NOFOLLOW,0o600);os.close(fd)
 need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE_DB')
 db=sqlite3.connect(p.resolve().as_uri()+'?mode=rw',uri=True,isolation_level=None,timeout=5)
 try:
  db.execute('PRAGMA foreign_keys=ON');db.execute('PRAGMA synchronous=FULL')
  if create:
   db.execute('PRAGMA journal_mode=DELETE');db.execute('BEGIN IMMEDIATE')
   db.execute(f'PRAGMA application_id={APP}');db.execute(f'PRAGMA user_version={VERSION}')
   db.execute('CREATE TABLE meta(scope TEXT,source TEXT,field_kind TEXT,capacity INTEGER)')
   db.execute('INSERT INTO meta VALUES(?,?,?,?)',(scope,SOURCE,FIELD,CAP))
   db.execute("CREATE TABLE sessions(g INTEGER PRIMARY KEY,state TEXT NOT NULL CHECK(state IN ('ACTIVE','CLOSED','INTERRUPTED','HOLD')),connected_wall INTEGER NOT NULL,connected_mono INTEGER NOT NULL,last_mono INTEGER NOT NULL)")
   db.execute("CREATE TABLE observations(seq INTEGER PRIMARY KEY,event_ms INTEGER NOT NULL UNIQUE,g INTEGER NOT NULL REFERENCES sessions(g),segment INTEGER NOT NULL,received_wall INTEGER NOT NULL,received_mono INTEGER NOT NULL,witness_mono INTEGER,raw TEXT NOT NULL,canonical TEXT NOT NULL,next_funding_ms INTEGER NOT NULL,schedule_pre_event INTEGER NOT NULL,absolute_clock TEXT NOT NULL)")
   db.execute('CREATE TABLE quality(key TEXT PRIMARY KEY,n INTEGER NOT NULL)')
   db.executemany('INSERT INTO quality VALUES(?,0)',((k,)for k in ('duplicate','gap','unknown_schedule','clock_unverified','prior_missing_witness','conflict','invalid','out_of_order','capacity','received')))
   db.commit();G.sync_dir(root)
  need(db.execute('PRAGMA application_id').fetchone()==(APP,) and db.execute('PRAGMA user_version').fetchone()==(VERSION,),'DB_ID')
  need(db.execute('SELECT * FROM meta').fetchall()==[(scope,SOURCE,FIELD,CAP)],'DB_SCOPE')
  yield db
 finally:db.close()
def bump(db,key):db.execute('UPDATE quality SET n=n+1 WHERE key=?',(key,))
def begin(root,scope,wall,mono):
 with connect(root,scope) as db:
  db.execute('BEGIN IMMEDIATE')
  need(not db.execute("SELECT 1 FROM sessions WHERE state='HOLD'").fetchone(),'PERMANENT_HOLD')
  db.execute("UPDATE sessions SET state='INTERRUPTED' WHERE state='ACTIVE'")
  if db.execute('SELECT 1 FROM observations WHERE witness_mono IS NULL LIMIT 1').fetchone():bump(db,'prior_missing_witness')
  g=db.execute('SELECT coalesce(max(g),0)+1 FROM sessions').fetchone()[0]
  db.execute("INSERT INTO sessions VALUES(?,'ACTIVE',?,?,?)",(g,wall,mono,mono));db.commit();return g
def end(root,scope,g,state):
 with connect(root,scope) as db:
  db.execute('BEGIN IMMEDIATE');db.execute("UPDATE sessions SET state=? WHERE g=? AND state='ACTIVE'",(state,g));db.commit()
def capture(root,scope,g,wire,wall,mono,witness_clock=time.monotonic_ns):
 with connect(root,scope) as db:
  db.execute('BEGIN IMMEDIATE')
  def fail(reason,key):
   bump(db,key);db.execute("UPDATE sessions SET state='HOLD' WHERE g=?",(g,));db.commit();return reason
  state=db.execute('SELECT state,last_mono FROM sessions WHERE g=?',(g,)).fetchone()
  need(state and state[0]=='ACTIVE','SESSION_NOT_ACTIVE')
  bump(db,'received')
  if type(mono) is not int or type(wall) is not int or mono<=state[1]:return fail('JOURNAL_HOLD','out_of_order')
  prev=db.execute('SELECT witness_mono FROM observations WHERE g=? ORDER BY seq DESC LIMIT 1',(g,)).fetchone()
  if prev and (prev[0] is None or mono<=prev[0]):return fail('JOURNAL_HOLD','out_of_order')
  db.execute('UPDATE sessions SET last_mono=? WHERE g=?',(mono,g))
  try:d=parse(wire)
  except Exception:return fail('SOURCE_CONTRACT','invalid')
  ev=d['E'];c=canonical(d)
  prior=db.execute('SELECT canonical FROM observations WHERE event_ms=?',(ev,)).fetchone()
  if prior:
   if prior[0]!=c:return fail('JOURNAL_HOLD','conflict')
   bump(db,'duplicate');db.commit();return 'REPLAY_NO_EFFECT'
  latest=db.execute('SELECT event_ms,g,segment,seq FROM observations ORDER BY seq DESC LIMIT 1').fetchone()
  if latest and ev<=latest[0]:return fail('JOURNAL_HOLD','out_of_order')
  if latest and latest[3]>=CAP:return fail('CAPACITY_HOLD','capacity')
  if (not latest or latest[3]%1000==0) and shutil.disk_usage(root).free<RESERVE:return fail('CAPACITY_HOLD','capacity')
  gap=bool(latest and ev-latest[0]>GAP_MS)
  if gap:bump(db,'gap')
  seg=1 if not latest else latest[2]+int(gap or latest[1]!=g)
  # Never assert an absolute venue/client clock relationship without external proof.
  future=int(d['T']>ev)
  if not future:bump(db,'unknown_schedule')
  bump(db,'clock_unverified')
  q=db.execute('INSERT INTO observations(event_ms,g,segment,received_wall,received_mono,raw,canonical,next_funding_ms,schedule_pre_event,absolute_clock) VALUES(?,?,?,?,?,?,?,?,?,?)',(ev,g,seg,wall,mono,wire,c,d['T'],future,'HOLD_ABSOLUTE_CLOCK_UNVERIFIED'));seq=q.lastrowid
  db.commit()
  witness=witness_clock()
  need(type(witness) is int and witness>mono,'DURABILITY_UNKNOWN')
  db.execute('BEGIN IMMEDIATE');need(db.execute('UPDATE observations SET witness_mono=? WHERE seq=? AND witness_mono IS NULL',(witness,seq)).rowcount==1,'DURABILITY_UNKNOWN');db.commit()
  return 'COMMITTED_WITNESSED'
def session(root,scope,feed,cn,cw,rotate,clock=time.monotonic_ns,wall=time.time_ns):
 g=begin(root,scope,cw,cn);reason='DURABILITY_UNKNOWN'
 try:
  while clock()<rotate:
   try:wire=feed.recv(min(G.RECV_TIMEOUT,max(.01,(rotate-clock())/1e9)))
   except Exception as e:reason=T.classify(e);break
   rx=clock();rw=wall()
   if rx>=rotate:reason='NORMAL_CONNECTION_ROTATION';break
   if wire=='':reason='SOURCE_UNKNOWN_CLOSE';break
   z=capture(root,scope,g,wire,rw,rx,clock)
   if z not in ('REPLAY_NO_EFFECT','COMMITTED_WITNESSED'):reason=z;break
  else:reason='NORMAL_CONNECTION_ROTATION'
 except Exception:reason='DURABILITY_UNKNOWN'
 finally:end(root,scope,g,'CLOSED' if reason=='NORMAL_CONNECTION_ROTATION' else 'INTERRUPTED' if reason in TRANSIENT else 'HOLD')
 return reason
def guard(root,scope):
 pri(root)
 if (root/'permanent-hold.json').exists():return False
 if not (root/'events.sqlite').exists():return True
 with connect(root,scope) as db:
  return not db.execute("SELECT 1 FROM sessions WHERE state='HOLD' LIMIT 1").fetchone() and db.execute('SELECT coalesce(max(seq),0) FROM observations').fetchone()[0]<CAP and shutil.disk_usage(root).free>=RESERVE
def preflight():
 pri(ROOT)
 need(G.sha(OLD)==OLD_PIN and G.sha(TRANSPORT)==TRANSPORT_PIN,'OLD_GUARD_PIN')
 need(G.websocket.__version__=='1.9.2' and not G.urllib.request.getproxies(),'NETWORK_ENVIRONMENT')
 need(all(p.is_file() and not p.is_symlink() and G.sha(p)==h for p,h in G.PINS.items()),'SOURCE_PIN')
 G.D.market_binding(G.META_ROOT,G.META_PRELOCK)
def live():
 os.umask(0o077)
 try:preflight()
 except Exception:return persist_permanent(ROOT,'LOCAL_PREPARATION')
 marker=ROOT/'start-authorized.json'
 need(marker.is_file() and not marker.is_symlink() and stat.S_IMODE(marker.stat().st_mode)==0o600,'START_NOT_AUTHORIZED')
 need(json.loads(marker.read_bytes())=={'status':'OWNER_AUTHORIZED_USDM_MARK_SOURCE_ONLY_R2','source':SOURCE,'service_code_sha256':G.sha(Path(__file__)),'scope':LIVE},'START_NOT_AUTHORIZED')
 # New generation may never attach to old DB or clear the old HOLD.
 need((PRIOR/'permanent-hold.json').is_file() and json.loads((PRIOR/'permanent-hold.json').read_bytes()).get('reason')=='UNKNOWN_TRANSPORT','PRIOR_HOLD_REQUIRED')
 # Read only service state; do not stop the old or unrelated services.
 import subprocess
 old_pid=subprocess.check_output(['systemctl','--user','show','df-fr-usdm-mark-source.service','-p','MainPID','--value'],text=True).strip()
 need(old_pid=='0','PRIOR_SOURCE_ACTIVE')
 fd=G.lock(ROOT)
 ws=None
 try:
  if not guard(ROOT,LIVE):return persist_permanent(ROOT,'JOURNAL_HOLD')
  if not (ROOT/'events.sqlite').exists():
   with connect(ROOT,LIVE,create=True):pass
  G.websocket.enableTrace(False)
  try:
   ws=T.connect(SOURCE,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
   need(ws.connected and ws.getstatus()==101,'HTTP_UPGRADE')
   cn=time.monotonic_ns();cw=time.time_ns()
   reason=session(ROOT,LIVE,T.Feed(ws,ROOT/'transport-failures-technical.jsonl'),cn,cw,cn+G.ROTATE_SECONDS*10**9)
  except Exception as e:
   reason=T.classify(e)
   if not isinstance(e,T.ReceiveOutcome):
    try:T.record_failure(ROOT/'transport-failures-technical.jsonl',reason,T.cls(e))
    except Exception:reason='DURABILITY_UNKNOWN'
  if ws is not None:
   try:ws.shutdown()
   except Exception:reason='DURABILITY_UNKNOWN'
  if reason in TRANSIENT:return G.EXIT_TRANSIENT
  return persist_permanent(ROOT,reason if reason in PERMANENT else 'LOCAL_PREPARATION')
 finally:os.close(fd)
if __name__=='__main__':
 try:sys.exit(live())
 except Exception:sys.exit(78)

