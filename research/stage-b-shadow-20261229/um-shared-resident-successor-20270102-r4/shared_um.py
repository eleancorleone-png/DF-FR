"""UM source-only shared resident adapter. Actual admission/route launch not armed.
Separates acquired public source identity from consumer registry/funding authority.
"""
from pathlib import Path
from types import SimpleNamespace
import os,sys,stat,sqlite3,contextlib,time,json,hashlib,importlib.util,re
from decimal import Decimal
import resident as S
H=Path.home();R=Path(__file__).resolve().parent
DEPLOY=H/'df-fr-um-shared-resident-successor-20270102-future-private-r4'
DIRECT=H/'df-fr-um-direct-route-tier-callback-20270102-source-only-r1/direct.py'
DIRECT_PIN='d85070542cda6af2c0c48c365b8b91133563fb3e698ba9ff4afc4b9511a94595'
HOST=H/'df-fr-pfr-um-direct-registry-host-20270102-source-only-r1/bounded.py'
HOST_PIN='7fb80804755876e64a7c6d15dfd4dba5bee3e63b31e870acfe3234dbc0b3e7ae'
DIRECTORY_SOURCE=H/'df-fr-market-scale-um-registry-refresh-directory-20270102-source-only-r1/bounded.py'
DIRECTORY_PIN='422ac05d02d3e56e0b273c24ce3236f5e16d125afd3d7bd5914d23bc06033766'
DIRECTORY_ROOT=H/'df-fr-market-scale-um-shared-resident-directory-20270102-private-r3'
JOURNAL=H/'df-fr-market-scale-native-20261230-synthetic/journal_candidate.py'
JOURNAL_PIN='7a337880a140beceb53697be572e632d2b259d25d0b903e6f015689665756fc1'
SCOPE='ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY';CAP=100000;NS=10**9;AGE=600*NS
def need(v,reason='UM_SHARED_HOLD'):
 if not v:raise ValueError(reason)
def sha(p):
 need(p.is_file() and p.resolve()==p);return hashlib.sha256(p.read_bytes()).hexdigest()
def pinload(p,d,n):
 need(sha(p)==d,'CODE_PIN');s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def verified_source_pins():
 need(sha(DIRECTORY_SOURCE)==DIRECTORY_PIN and sha(JOURNAL)==JOURNAL_PIN and sha(DIRECT)==DIRECT_PIN,'SOURCE_PIN_CLOSURE')
 return True
def route_identity(c):
 i=c['identity'];sym=i['symbol'];base=i['base_asset']
 need(type(base)is str and base not in ('BTC','ETH','SOL') and sym==base+'USDT' and re.fullmatch('[A-Z0-9]{1,30}USDT',sym) is not None,'NONFROZEN_PRODUCT')
 need(i['quote_asset']==i['settle_asset']=='USDT' and c['source']=='wss://fstream.binance.com/market/ws/'+sym.lower()+'@kline_1m','PRODUCT_ROUTE')
 return sym,c['source']
def acquisition_route(c,p,s,us,b,st,now,wall):
 """Only callable with outputs of the exact reviewed direct host.proof().
 Fresh directory admitted once; raw route identity is still checked on every frame.
 Rule registry leases are intentionally not part of raw source continuity.
 """
 sym,url=route_identity(c)
 need(sym in us and st['boot']==b.boot() and 0<=now-st['end_mono']<=AGE and 0<=wall-st['end_wall']<=AGE,'FRESH_DIRECTORY')
 # Existing parser already verifies raw product timestamps and kline contract.
 base=p.select_parser(s,sym)
 def parse(expected,wire,rx_wall,rx_mono,cw,cn,idx,lw):
  need(expected==sym and st['boot']==b.boot() and rx_mono>=st['end_mono'],'SOURCE_BOUND')
  return base(s.P,wire,rx_wall,rx_mono,cw,cn,idx,lw)
 D=pinload(DIRECT,DIRECT_PIN,'um_shared_direct')
 return D.DirectRoute(('UM',sym),url,sym,sym.lower()+'@kline_1m',parse,s.P.safe_json)
def observation_only(state,event):
 need(set(event)=={'session_id','record_index','received_mono_ns','open_ms','event_ms','open','close'},'SOURCE_EVENT')
 i=event['record_index'];need(type(i)is int and i>=1,'SOURCE_INDEX')
 if state is None:need(i==1,'SOURCE_NEW_SEGMENT')
 else:need(state=={'index':i-1,'session_id':event['session_id']},'SOURCE_STATE')
 return {'state':{'index':i,'session_id':event['session_id']},'receipt':{'scope':'UM_SHARED_OBSERVATION_ONLY','record_index':i,'actual_orders':0,'economic_values_output':0}}
def driver_G():
 # Official USD-M stream heartbeat nominal 180s, server receive-pong timeout 600s.
 # HeartbeatFeed has 360s observation budget; 60s independent silence budget.
 return SimpleNamespace(ROTATE_SECONDS=23*3600,RECV_TIMEOUT=60,shutdown_message=lambda _:False,C=SimpleNamespace(advance=observation_only))
def run_source_only(*,root,route,journal,transport,connector,guard,pre_connect,clock,max_attempts=6,max_seconds=600,max_streak=6):
 """Synthetic harness only. Root must be a new private fixture. No actual
 connector/path selection inside this source-only harness.
 """
 verified_source_pins();need(root.name.startswith('fixture-') and root.parent==R,'SYNTHETIC_ROOT')
 S.private_root(root);journal.R=root;db=root/'live.sqlite'
 journal.init(db,'SYNTHETIC_CONTROL',CAP,source=route.source)
 return S.run(root=root,G=driver_G(),T=transport,connector=connector,writer_factory=lambda cn,cw:route.writer(journal,db,cn,cw,cw),clock=clock,guard=lambda:(guard(),S.metadata_gate(db,CAP)),pre_connect=pre_connect,scope='SOURCE_ONLY_SYNTHETIC',max_attempts=max_attempts,max_seconds=max_seconds,max_streak=max_streak)

# Metadata-only source admission and short private program data handoff.
# Never return any row to model/tool output; consumer receives event locally.
def inode(path):
 s=path.lstat();need(path.resolve()==path and stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==0o600 and s.st_uid==os.getuid(),'SOURCE_INODE')
 return [s.st_dev,s.st_ino]
def validate_descriptor(d,now,boot):
 need(set(d)=={'scope','namespace','path','db_identity','source','symbol','boot','lease_end_ns','capacity'},'DESCRIPTOR_SCHEMA')
 need(d['scope'] in (SCOPE,'SYNTHETIC_CONTROL') and d['boot']==boot and type(d['lease_end_ns'])is int and now<d['lease_end_ns'] and type(d['namespace'])is str and re.fullmatch('[0-9a-f]{64}',d['namespace']) is not None,'DESCRIPTOR_AUTH')
 sym=d['symbol'];need(type(sym)is str and re.fullmatch('[A-Z0-9]{1,30}USDT',sym) and sym not in ('BTCUSDT','ETHUSDT','SOLUSDT') and d['source']=='wss://fstream.binance.com/market/ws/'+sym.lower()+'@kline_1m','DESCRIPTOR_ROUTE')
 path=Path(d['path']);need(path.name=='live.sqlite' and path.is_absolute() and path.parent.resolve()==path.parent and stat.S_IMODE(path.parent.stat().st_mode)==0o700 and path.parent.stat().st_uid==os.getuid(),'DESCRIPTOR_PATH')
 need(d['db_identity']==inode(path) and d['capacity']==CAP,'DESCRIPTOR_DB')
 if d['scope']=='SYNTHETIC_CONTROL':need(path.parent.parent==R and path.parent.name.startswith('fixture-'),'FIXTURE_SCOPE')
 else:
  need(R==DEPLOY and path==DEPLOY/'live.sqlite' and not os.path.lexists(DEPLOY/'resident-terminal.json'),'SOURCE_ONLY_OR_TERMINAL')
  identity=DEPLOY/'source-identity.private.json';inode(identity);need(json.loads(identity.read_bytes())==d,'SOURCE_DESCRIPTOR_CHANGED')
  a=DEPLOY/'source-authorized.private.json';inode(a);need(sha(a)==d['namespace'],'SOURCE_AUTH_CHANGED')
 return path
@contextlib.contextmanager
def short_read(path):
 c=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,isolation_level=None,timeout=.1);deadline=time.monotonic()+1
 try:
  c.execute('PRAGMA query_only=ON');c.set_progress_handler(lambda:int(time.monotonic()>=deadline),1000);c.execute('BEGIN');yield c
 finally:
  try:c.rollback()
  finally:c.close()
 need(time.monotonic()<deadline,'READ_BUDGET')
def active(c,d):
 need(c.execute('PRAGMA application_id').fetchone()==(0x4446524a,) and c.execute('PRAGMA user_version').fetchone()==(1,),'SOURCE_SCHEMA')
 need(c.execute('SELECT scope,source,capacity FROM meta WHERE singleton=1').fetchone()==(d['scope'],d['source'],d['capacity']),'SOURCE_META')
 need(c.execute("SELECT count(*) FROM sessions WHERE state='HOLD'").fetchone()==(0,) and c.execute("SELECT count(*) FROM segments WHERE state='HOLD'").fetchone()==(0,),'SOURCE_HOLD')
 g=c.execute("SELECT generation,connected_mono FROM sessions WHERE state='ACTIVE'").fetchall()
 s=c.execute("SELECT generation,segment,last_index FROM segments WHERE state='ACTIVE'").fetchall()
 need(len(g)==len(s)==1 and g[0][0]==s[0][0],'ACTIVE_SEGMENT')
 gen,seg,n=s[0];need(type(n)is int and n>=1 and c.execute('SELECT count(*),min(record_index),max(record_index) FROM observations WHERE generation=? AND segment=?',(gen,seg)).fetchone()==(n,1,n),'SEGMENT_CONTIGUITY')
 return gen,seg,n,g[0][1]
def open_cursor(d,now,boot):
 """No payload. New consumer cohort starts after current active witnessed
 index, never resumes old capital or fills a missed interval."""
 path=validate_descriptor(d,now,boot)
 with short_read(path) as c:
  gen,seg,n,cn=active(c,d)
  last=c.execute('SELECT seq,open_ms,witness_mono,received_mono FROM observations WHERE generation=? AND segment=? AND record_index=?',(gen,seg,n)).fetchone()
 need(last is not None and type(last[2])is int and cn<last[3]<last[2]<=now,'CURSOR_WITNESS')
 need(inode(path)==d['db_identity'],'SOURCE_CHANGED')
 return {'namespace':d['namespace'],'generation':gen,'segment':seg,'last_index':n,'last_seq':last[0],'last_open_ms':last[1],'last_witness_ns':last[2],'not_before_ns':now,'pending':False}
def read_next(d,cursor,now,boot):
 """Local consumer only: exact fresh next witnessed event; no economic receipt
 or consumer state reads, no network, no late/cross-gap stitching."""
 path=validate_descriptor(d,now,boot)
 need(cursor['namespace']==d['namespace'] and cursor['not_before_ns']<=now and cursor['pending'] is False,'CURSOR_SCOPE')
 with short_read(path) as c:
  gen,seg,n,cn=active(c,d)
  need((gen,seg)==(cursor['generation'],cursor['segment']),'SOURCE_SEGMENT_CHANGED_SEAL')
  idx=cursor['last_index']+1;need(n in (idx-1,idx),'SOURCE_ADVANCED_SEAL')
  if n==idx-1:return None
  md=c.execute('SELECT seq,open_ms,event_ms,received_mono,witness_mono FROM observations WHERE generation=? AND segment=? AND record_index=?',(gen,seg,idx)).fetchone()
  need(md is not None and md[0]==cursor['last_seq']+1 and md[1]==cursor['last_open_ms']+60000 and cn<md[3] and cursor['not_before_ns']<md[3],'FRESH_NEXT')
  if md[4] is None:return None
  need(md[3]<md[4]<=now,'DURABLE_WITNESS')
  row=c.execute('SELECT bar FROM observations WHERE generation=? AND segment=? AND record_index=?',(gen,seg,idx)).fetchone()
 need(inode(path)==d['db_identity'] and row is not None and type(row[0])is bytes and 0<len(row[0])<=65536,'PRIVATE_BAR')
 k=json.loads(row[0]);need(type(k)is dict and type(k['o'])is str and type(k['c'])is str and all(Decimal(k[x]).is_finite() and Decimal(k[x])>0 for x in ('o','c')),'BAR_FIELDS')
 e={'session_id':f"GEN-{gen}-SEG-{seg}",'record_index':idx,'received_mono_ns':md[3],'open_ms':md[1],'event_ms':md[2],'open':k['o'],'close':k['c']}
 return {'event':e,'witness_mono_ns':md[4],'cursor':{'namespace':d['namespace'],'generation':gen,'segment':seg,'last_index':idx,'last_seq':md[0],'last_open_ms':md[1],'last_witness_ns':md[4],'not_before_ns':now,'pending':True}}
def advance_after_lock(result,locked_ns):
 # Consumer calls after durable decision lock; next event must arrive after it.
 need(result['cursor']['pending'] is True and type(locked_ns)is int and locked_ns>result['witness_mono_ns'] and locked_ns>=result['cursor']['not_before_ns'],'CONSUMER_CAUSAL_LOCK')
 c=dict(result['cursor']);c['not_before_ns']=locked_ns;c['pending']=False;return c
if __name__=='__main__':raise SystemExit(78)
