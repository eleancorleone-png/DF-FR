"""One-shot non-position research proposition from six witnessed USDM bars.
No live invocation without new explicit authorization; no execution or economics.
"""
import os,sys,json,time,hashlib,stat,importlib.util,decimal,subprocess,importlib.metadata
from pathlib import Path
from df_fr_runtime import typed_rank_generator as G
from df_fr_runtime import typed_rank_contract as C
R=Path(__file__).resolve().parent
H=R.parent/'df-fr-usdm-cross-source-readside-20261229-private'
SEEDS=R.parent/'df-fr-wide-shadow-seeds-20261229-private/candidate-seeds.json'
K=R.parent/'df-fr-usdm-transport-recovery-r2-20261229-private/sol-g2/live.sqlite'
PINS={SEEDS:'029cc1099e93a69741486885f02f0e3258c87ff64c81d7ec5548dd793634c902',H/'readside.py':'92bc6c196f6acd3560ca2d595944bcfce3637f21b3f186a19cf5a4147836f80a',Path(G.__file__):'6f407641fe2fb2108a8ee7e3dc4abb977dd82281f7dd0ac212a798e4fef734ed',Path(C.__file__):'8e3400b1da165da973e1484edb79cac87fa8112c0f1619a77c6f9eafeef06baa'}
D=decimal.Decimal
ENV=R.parent/'df-fr-usdm-ast-compatible-env-20261229-private'
SAFE=ENV/'safe_failure.py'
SAFE_PIN='d67b743fa5996fb090fca7164ebb3168334b95e86668af98caa2aea21de2592c'
STAGE='DEPENDENCY_IMPORT'
DEC=R.parent/'df-fr-shared-arrival-decimal-r1-20261229-private/consumer_decimal.py'
DEC_PIN='88b22f172202031356043350cfe54424fc926652b84435523a25773744dab37a'
def need(v,tag):
 if not v:raise ValueError(tag)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load():
 need(all(sha(p)==h for p,h in PINS.items()),'PIN')
 spec=importlib.util.spec_from_file_location('isolated_kline_readside',H/'readside.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
 a.WINDOW=6 # isolated module instance; no change to original 60-bar experiment
 return a
def numeric_domain():
 need(DEC.is_file() and not DEC.is_symlink() and sha(DEC)==DEC_PIN,'DECIMAL_PIN')
 spec=importlib.util.spec_from_file_location('pinned_shared_decimal_r1',DEC);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 return m
def seeds():
 q=json.loads(SEEDS.read_bytes())
 need(q['scope']=='RESEARCH_ONLY_NO_MARKET_NO_ECONOMICS' and q['grammar']=='M12_S0_TYPED_BOOL_V1' and len(q['rows'])==12,'SEED_DOMAIN')
 def zero_sign_ast(x):
  if x[0]=='term':return x in [['term','b',True],['term','b',False]]
  if x[0] in ('gt','lt'):return len(x)==3 and x[1] in [['term','n',k] for k in ('body','delta1','delta5')] and x[2]==['term','n','0']
  return x[0]=='and' and len(x)==3 and all(zero_sign_ast(y) and y[0] in ('gt','lt') for y in x[1:])
 for r in q['rows']:
  a=r['ast'];need(zero_sign_ast(a) and G.validate_ast(a)==C.ast_count(a) and G.contentid(a)==C.astid(a)==r['native_candidate_id'],'NATIVE_AST')
 need(len({r['native_candidate_id'] for r in q['rows']})==12,'DUP_SEED')
 return q['rows']
def propose(rows,cut):
 n=numeric_domain()
 need(len(rows)==6,'WARMUP')
 for i,z in enumerate(rows):
  need(z['rx']<z['witness']<=cut and z['bar']['x'] is True,'WITNESS')
  if i:
   z0=rows[i-1];need(z['label']==z0['label']+60000 and z['index']==z0['index']+1 and z['rx']>z0['witness'],'GAP')
  for k in ('o','c'):
   n.price(z['bar'][k])
 with decimal.localcontext(n.fixed_context(256)):
  c=n.price(rows[-1]['bar']['c']);features={'body':c-n.price(rows[-1]['bar']['o']),'delta1':c-n.price(rows[-2]['bar']['c']),'delta5':c-n.price(rows[0]['bar']['c'])}
  out=[{'candidate_id':r['native_candidate_id'],'predicate':G.evaluate(r['ast'],features),'scope':'MECHANISM_PREDICATE_ONLY','position_target':None,'risk_budget':None} for r in seeds()]
 need(all(type(x['predicate'])is bool for x in out),'BOOLEAN')
 return out
def snapshot():
 boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
 raw=subprocess.check_output(['systemctl','--user','show','df-fr-usdm-source.service','-p','ActiveState','-p','SubState','-p','MainPID','-p','InvocationID','-p','ExecMainStartTimestampMonotonic','-p','FragmentPath'],text=True,timeout=3)
 q=dict(x.split('=',1) for x in raw.splitlines())
 need(boot and q['ActiveState']=='active' and q['SubState']=='running' and int(q['MainPID'])>0 and Path('/proc',q['MainPID']).exists(),'SERVICE')
 need(Path(q['FragmentPath']).resolve()==K.parent.parent/'df-fr-usdm-source.service' and q['InvocationID'] and q['InvocationID']!='0'*32 and int(q['ExecMainStartTimestampMonotonic'])>0,'SERVICE_IDENTITY')
 return {'pid':q['MainPID'],'epoch':{'boot':boot,'invocation':q['InvocationID'],'start_mono_ns':int(q['ExecMainStartTimestampMonotonic'])*1000,'scope':'KLINE'}}
def source_state(db,S,epoch,cut):
 need(db.execute('PRAGMA application_id').fetchone()==(S.J.APP_ID,) and db.execute('PRAGMA user_version').fetchone()==(S.J.VERSION,),'DB_SCHEMA')
 need(db.execute('SELECT scope,source FROM meta').fetchall()==[(S.SCOPE,S.SOURCE)],'SOURCE_IDENTITY')
 q=db.execute("SELECT generation,connected_mono FROM sessions WHERE state='ACTIVE'").fetchall();need(len(q)==1,'SESSION')
 g,cn=q[0];need(epoch['start_mono_ns']<=cn<cut,'EPOCH')
 z=db.execute("SELECT generation,segment,last_index FROM segments WHERE state='ACTIVE'").fetchall();need(len(z)==1 and z[0][0]==g,'SEGMENT')
 _,sg,last=z[0];need(type(last)is int and last>=0,'INDEX')
 need(not db.execute("SELECT 1 FROM sessions WHERE state='HOLD' LIMIT 1").fetchone() and not db.execute("SELECT 1 FROM segments WHERE state='HOLD' LIMIT 1").fetchone(),'HOLD')
 return {'generation':g,'segment':sg,'connected_mono_ns':cn,'last_index':last,'source':S.SOURCE,'scope':S.SCOPE}
def source_unheld():
 p=K.parent/'permanent-hold.json';need(not p.exists() and not p.is_symlink(),'SOURCE_HOLD')
def store(p,v):
 with p.open('x') as f:
  json.dump(v,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(p.parent,os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
def safe_module():
 need(SAFE.is_file() and not SAFE.is_symlink() and sha(SAFE)==SAFE_PIN,'SAFE_PIN')
 spec=importlib.util.spec_from_file_location('pinned_safe_failure',SAFE);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 return m
def preflight():
 # Exact isolated interpreter, version and public source import chain before any reservation.
 need(Path(sys.executable)==ENV/'venv/bin/python' and Path(sys.prefix)==ENV/'venv','INTERPRETER')
 need(importlib.metadata.version('df-fr-runtime')=='0.5.14.post3+ura170.1.ebr05.faber1.ket01.sourcebound2.pair1.readside1.cultivation1.declared1.ura220.ura234.wide1.readside1' and importlib.metadata.version('websocket-client')=='1.9.2' and importlib.metadata.version('deap')=='1.4.3' and importlib.metadata.version('numpy')=='2.3.5','ENV_VERSION')
 safe_module();numeric_domain();seeds();a=load();s,m=a.adapters(R)
 need(s.websocket.__version__=='1.9.2' and callable(m.parse) and s.J.R==R and s.J.SOURCE==s.SOURCE and a.WINDOW==6,'ADAPTER_IMPORT')
 return a,s
def failure(stage,e,name):
 try:out=safe_module().safe_failure(stage,e)
 except Exception:out={'status':'HOLD_LOCAL_NO_RETRY','stage':'UNKNOWN_STAGE','exception_class':'OTHER','market_values_output':0,'network_requests':0,'economic_scoring':0,'real_orders':0}
 try:store(R/name,out)
 except Exception:pass
 print(json.dumps(out,sort_keys=True))
def live():
 global STAGE
 os.umask(0o077)
 STAGE='AUTHORIZATION'
 marker=R/'authorized.json'
 need(marker.is_file() and not marker.is_symlink() and stat.S_IMODE(marker.stat().st_mode)==0o600,'AUTH')
 need(json.loads(marker.read_bytes())=={'scope':'ONE_USDM_KLINE_PREDICATE_PROPOSAL_NO_POSITIONS','entry_sha256':sha(Path(__file__))},'AUTH')
 STAGE='DEPENDENCY_IMPORT';a,s=preflight()
 STAGE='RESERVATION';store(R/'reservation.json',{'status':'ONE_READ_RESERVED'})
 STAGE='SOURCE_SERVICE_EPOCH';source_unheld();before=snapshot();cut=time.monotonic_ns()
 STAGE='SOURCE_STATE';db=a.ro(K)
 try:
  binding=source_state(db,s,before['epoch'],cut)
  STAGE='WITNESSED_WINDOW';rows=a.krows(db,s,before['epoch'],cut,s.SCOPE)
  need(binding['last_index']==rows[-1]['index'],'LATEST_AT_CUT')
 finally:db.close()
 STAGE='NUMERIC_PREDICATES';pred=propose(rows,cut)
 STAGE='SOURCE_SERVICE_EPOCH';need(before==snapshot(),'EPOCH_CHANGED');source_unheld()
 private={'schema':'df-fr/usdm-research-predicate/v1','observed_service':before,'binding':binding,'cut_mono_ns':cut,'minimum_label_exclusive':rows[-1]['label'],'input_rows':rows,'predicates':pred,'market_domain':'NOT_QUALIFIED','position_proposal':'HOLD_NO_USDM_RISK_MAPPING','future_observation':'NOT_RUN'}
 STAGE='COMMIT_PROPOSAL';store(R/'proposal.private.json',private)
 # The post-fsync local monotonic witness is the earliest admissible future
 # observation tick. Arrival-later does NOT establish exchange-time ordering.
 STAGE='COMMIT_WITNESS';after=time.monotonic_ns()
 need(after>cut and before==snapshot(),'EPOCH_CHANGED');source_unheld()
 store(R/'commit-witness.private.json',{'proposal_sha256':sha(R/'proposal.private.json'),'witness_mono_ns':after,'observed_service':before,'binding':binding,'future_observation_rule':'NEW_CONTIGUOUS_CLOSED_LABEL_AND_RECEIVE_STRICTLY_AFTER_COMMIT_WITNESS_SAME_OBSERVED_BOOT_PID_INVOCATION_AND_SESSION_SEGMENT','absolute_venue_clock':'HOLD','cross_boot_db_custody':'UNKNOWN_NO_PERSISTED_BOOT'})
 store(R/'technical.json',{'status':'PASS_PRIVATE_FORWARD_PREDICATE_COMMIT_ONLY','source_bars':6,'predicates_committed':12,'positions_proposed':0,'risk_mapping':'HOLD','future_observation':'NOT_RUN','formal_qualification':'NOT_EVALUATED','market_values_output':0,'derived_predicates_output':0,'private_hashes_output':0,'source_time_values_output':0,'network_requests':0,'economic_scoring':0,'real_orders':0,'virtual_fills':0})
if __name__=='__main__':
 if sys.argv[1:]==['--preflight']:
  try:preflight();print(json.dumps({'status':'PASS_PUBLIC_IMPORT_PREFLIGHT_ONLY','market_values_output':0,'source_reads':0,'network_requests':0,'reservations_created':0}))
  except Exception as e:failure('DEPENDENCY_IMPORT',e,'preflight-hold-technical.json');sys.exit(78)
 elif not sys.argv[1:]:
  try:live();print((R/'technical.json').read_text())
  except Exception as e:failure(STAGE,e,'proposal-hold-technical.json');sys.exit(78)
 else:sys.exit(78)
