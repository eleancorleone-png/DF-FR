"""Read-only USDM Kline/mark arrival-association; no orders, PnL, funding settlement or live invocation."""
import os,json,sqlite3,stat,hashlib,importlib.util,bisect
from pathlib import Path
R=Path(__file__).resolve().parent
REC=Path('/home/northstarlab/df-fr-usdm-transport-recovery-r2-20261229-private/recover-service.py')
MARK=Path('/home/northstarlab/df-fr-usdm-mark-field-service-r2-20261229-private/service.py')
BIND=Path('/home/northstarlab/df-fr-usdm-mark-funding-binding-20261229-private/field-binding.py')
C5=Path('/home/northstarlab/df-fr-usdm-linear-c5-fixture-20261229-private/usdm_linear_fixture.py')
PINS={REC:'6f4beecb8a6761150abf01ac7461cbb54f55d280865d25a8ef03100bd12f824f',MARK:'54ddd04675f5a583ec161684d0d30d1fbf0fd2abe0f2f7e9125cad8d29d3089c',BIND:'9e25bdd3e067ea489bc2343f470353d06c8ae4ec3efd5d238b3d811e7cfcfee8',C5:'1e3c3a9aaf947ae4d0fb586dff054fba49159d27d657b62af0d05624f2d3c49c'}
WINDOW=60
MAX_ARRIVAL_AGE_NS=15_000_000_000
def need(b,c):
 if not b:raise ValueError(c)
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(name,p):
 need(h(p)==PINS[p],'SOURCE_PIN')
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def adapters(synth_root):
 need(all(h(p)==v for p,v in PINS.items()),'SOURCE_PIN')
 G=load('g2_source_readside',REC);S,T=G.bind('sol',synth_root,fixture={})
 M=load('mark_source_readside',MARK)
 return S,M
def ro(path):
 p=Path(path)
 need(p.is_absolute() and p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE_DB')
 d=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True,isolation_level=None,timeout=5)
 d.execute('PRAGMA query_only=ON');d.execute('BEGIN');return d
def epoch(e,connected,cut,scope):
 need(type(e)is dict and set(e)=={'boot','invocation','start_mono_ns','scope'} and e['scope']==scope,'EPOCH_SCOPE')
 need(type(e['boot'])is str and type(e['invocation'])is str and type(e['start_mono_ns'])is int and 0<e['start_mono_ns']<=connected<cut,'SESSION_EPOCH')
def krows(d,S,e,cut,scope):
 need(d.execute('PRAGMA application_id').fetchone()==(S.J.APP_ID,) and d.execute('PRAGMA user_version').fetchone()==(S.J.VERSION,),'K_DB_SCHEMA')
 need(d.execute('SELECT scope,source FROM meta').fetchall()==[(scope,S.SOURCE)],'K_SOURCE')
 ss=d.execute("SELECT generation,connected_wall,connected_mono,lock_wall FROM sessions WHERE state='ACTIVE'").fetchall()
 need(len(ss)==1,'K_ACTIVE');g,cw,cn,lw=ss[0];epoch(e,cn,cut,'KLINE')
 need(not d.execute("SELECT 1 FROM observations WHERE generation=? AND witness_mono IS NULL LIMIT 1",(g,)).fetchone(),'K_MISSING_WITNESS')
 seg=d.execute("SELECT segment FROM segments WHERE generation=? AND state='ACTIVE'",(g,)).fetchall();need(len(seg)==1,'K_SEGMENT');sg=seg[0][0]
 z=d.execute('SELECT open_ms,event_ms,record_index,received_mono,witness_mono,envelope,bar FROM observations WHERE generation=? AND segment=? AND witness_mono<=? ORDER BY record_index DESC LIMIT ?',(g,sg,cut,WINDOW)).fetchall()
 need(len(z)==WINDOW,'K_WINDOW_INSUFFICIENT');z.reverse()
 out=[]
 for i,(label,event,idx,rx,wit,env,bar) in enumerate(z):
  need(cn<rx<wit<=cut,'K_CAUSALITY')
  if i:need(label==out[-1]['label']+60000 and idx==out[-1]['index']+1 and rx>out[-1]['witness'] and event>out[-1]['event'],'K_CONTINUITY')
  q=json.loads(env);r,_=S.D.validate_frame(S.P,q['wire_text'],q['received_wall_ns'],rx,cw,cn,idx,lw)
  need(r==q and q['event_ms']==event and q['open_ms']==label and q['payload']['k']==json.loads(bar),'K_WIRE_BINDING')
  out.append({'label':label,'event':event,'index':idx,'rx':rx,'witness':wit,'bar':q['payload']['k']})
 return out
def mrows(d,M,e,cut,scope,first,last):
 need(d.execute('PRAGMA application_id').fetchone()==(M.APP,) and d.execute('PRAGMA user_version').fetchone()==(M.VERSION,),'M_DB_SCHEMA')
 need(d.execute('SELECT scope,source,field_kind FROM meta').fetchall()==[(scope,M.SOURCE,M.FIELD)],'M_SOURCE')
 ss=d.execute("SELECT g,connected_mono FROM sessions WHERE state='ACTIVE'").fetchall()
 need(len(ss)==1,'M_ACTIVE');g,cn=ss[0];epoch(e,cn,cut,'MARK')
 need(not d.execute("SELECT 1 FROM observations WHERE g=? AND witness_mono IS NULL LIMIT 1",(g,)).fetchone(),'M_MISSING_WITNESS')
 # Latest segment as of cut; a later reconnect/gap never resurrects old marks.
 sg=d.execute('SELECT max(segment) FROM observations WHERE g=? AND witness_mono<=?',(g,cut)).fetchone()[0]
 need(sg is not None,'M_SEGMENT')
 z=d.execute('SELECT event_ms,received_mono,witness_mono,raw,canonical,next_funding_ms,schedule_pre_event FROM observations WHERE g=? AND segment=? AND witness_mono>=? AND witness_mono<? ORDER BY witness_mono',(g,sg,max(0,first-MAX_ARRIVAL_AGE_NS),last)).fetchall()
 out=[]
 for event,rx,wit,raw,canonical,boundary,pending in z:
  need(cn<rx<wit<=cut,'M_CAUSALITY')
  if out:need(0<event-out[-1]['event']<=M.GAP_MS and rx>out[-1]['witness'],'M_CONTINUITY')
  v=M.parse(raw);need(M.canonical(v)==canonical and v['E']==event and v['T']==boundary and int(boundary>event)==pending,'M_WIRE_BINDING')
  out.append({'event':event,'witness':wit,'raw':v,'pending_known_before_source_event':bool(pending)})
 return out
def bind(kdb,mdb,S,M,ke,me,cut,kscope,mscope):
 need(type(cut)is int and cut>0 and ke['boot']==me['boot'] and ke['invocation']!=me['invocation'],'BOOT_OR_INVOCATION')
 kd=ro(kdb);md=ro(mdb)
 try:
  k=krows(kd,S,ke,cut,kscope)
  m=mrows(md,M,me,cut,mscope,k[0]['rx'],k[-1]['rx'])
  t=[r['witness'] for r in m];pairs=[]
  for r in k:
   i=bisect.bisect_left(t,r['rx'])-1
   need(i>=0 and 0<r['rx']-t[i]<=MAX_ARRIVAL_AGE_NS,'M_ASOF_FRESHNESS')
   a=m[i];pairs.append({'kline':r,'mark':a})
  return {'status':'PASS_ARRIVAL_ASSOCIATION_ONLY','closed_bars':len(k),'matched_prior_mark':len(pairs),'pending_schedule_source_event_count':sum(x['mark']['pending_known_before_source_event'] for x in pairs),'settled_funding':'UNKNOWN_NO_SETTLED_HISTORY','execution_price':'UNKNOWN_NO_BBO_FILL','position_economics':'NOT_RUN','absolute_cross_clock':'HOLD','formal_qualification':'NOT_EVALUATED','market_values_output':0,'economic_values_output':0,'real_orders':0},pairs
 finally:kd.close();md.close()

