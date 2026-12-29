"""Single new USD-M metadata-only candidate using existing parameterized source and shared transport R2."""
import os,sys,json,time,hashlib,stat,ssl,urllib.request,importlib.util
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;H=R.parent
PARAM=H/'df-fr-usdm-parameterized-source-20261229-private/service.py'
TRANSPORT=H/'df-fr-shared-transport-r2-20261229-private/transport_r2.py'
PROP=H/'df-fr-combined-source-capacity-20261229-private'
DIR=H/'df-fr-universe-public-snapshot-20261229-private'
PINS={PARAM:'8155ec6a327086561ad52043747905c8bb1983f804e108404cbdd60ffe4b1c38',TRANSPORT:'d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3',PROP/'metadata-proposals-technical.json':'a3a4d7ecf8ea24d8d532e47b931a3c63b843335f860a48ad69a5548d27a70812'}
INPUTS=(PROP/'technical-proposals.private.json',DIR/'USDM_PERPETUAL-metadata.private.json',H/'df-fr-usdm-parameterized-source-20261229-private/lane-002/config.private.json',H/'df-fr-shared-arrival-journal-20261229-private/spot-parameterized-r1/lane-01/binding.private.json',H/'df-fr-shared-arrival-journal-20261229-private/spot-expansion-r2/lane-02/binding.private.json',H/'df-fr-coinm-source-20261229-private/perp/binding.private.json',H/'df-fr-coinm-source-20261229-private/dated/binding.private.json')
AGE_FILES=('USDM_PERPETUAL-metadata.private.json','USDM_PERPETUAL-ticker.private.json','technical.json','proposals.private.json')
def need(v,c='LOCAL_PREPARATION'):
 if not v:raise ValueError(c)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 need(sha(p)==PINS[p],'PIN');s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def private(p):
 need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE_INPUT');return json.loads(p.read_bytes())
def freshness():
 # Old snapshot has no persisted receipt-monotonic field. Its finite program
 # writes raw files on receipt and enforces same-process max age. These local
 # file ages are strictly a bounded preparation proxy, not venue-current status.
 now=time.time()
 return all((DIR/n).is_file() and 0<=now-(DIR/n).stat().st_mtime<=2*3600 for n in AGE_FILES)
def trace():
 need(all(sha(p)==h for p,h in PINS.items()),'PIN')
 P=load('new_um_parameterized',PARAM);S=P.load('new_um_base_service',P.OLD)
 a,m,*bound=[private(p)for p in INPUTS]
 need(a['schema']=='METADATA_ONLY_DEFERRED_TECHNICAL_PROPOSALS' and a['snapshot_current_status']=='UNKNOWN','PROPOSAL_SCOPE')
 opts=a['proposals']['USDM_PERPETUAL'];need(len(opts)==2,'PROPOSAL_COUNT')
 c=opts[0];x=c['identity'];b=x['base_asset']
 excluded={'BTC','ETH','SOL'}|{q['identity']['base_asset']for q in bound}
 need(b not in excluded and c['status']=='METADATA_ONLY_NOT_CURRENTLY_PROVEN' and c['source_service']=='NOT_CONNECTED' and not c['execution_authorized'] and c['formal_qualification']=='NOT_EVALUATED','FROZEN_EXISTING_TLS_HOLD')
 # Explicit one-row adapter for existing pure metadata-binding validator only.
 # This is not a claim that the old source selected this market or its metric ranking.
 mid=P.digest({k:x[k]for k in sorted(x)if k not in ('source_id','asset_key')})
 shaped={'USDM_PERPETUAL':{'schema':'df-fr/research-universe-proposals/v1','selected_market_ids':[mid],'rows':[{'market_id':mid,'identity':x,'disposition':'RESEARCH_OBSERVATION_PROPOSAL_ONLY','execution_authorized':False,'formal_qualification':'NOT_EVALUATED','compatible_material_ids':[]}]}}
 cfg=P.source_config(shaped,m,S.D.positive)
 need(cfg['identity']==x,'IDENTITY')
 return P,S,cfg
def root():
 p=R/'lane-003';need(p.is_dir() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o700,'LANE_ROOT');return p
def prelock(cfg):
 return {'private_config_sha256':P_digest(cfg),'private_input_sha256':{str(p):sha(p) for p in INPUTS},'code_sha256':sha(Path(__file__)),'source_pins':{str(p):h for p,h in PINS.items()},'local_age_policy':'FILE_MTIME_PROXY_WITHIN_2H_NO_PERSISTED_MONOTONIC_NOT_CURRENT_VENUE_STATUS'}
def P_digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')).hexdigest()
def bind(P,S,cfg,p,synthetic=False):
 T=load('new_um_shared_transport_r2',TRANSPORT)
 S=P.bind_runtime(S,p,cfg);S.classify=T.classify;S.TRANSIENT=set(T.TRANSIENT)|{'NORMAL_CONNECTION_ROTATION'};S.PERMANENT=set(S.PERMANENT)|T.PERMANENT
 if synthetic:S.J.SCOPES=('SYNTHETIC_CONTROL',)
 need(all(sha(k)==h for k,h in S.PINS.items()),'SOURCE_PIN')
 return S,T
def prepare():
 p=root();need(not any(p.iterdir()),'NOT_EMPTY');need(freshness(),'DIRECTORY_AGE_HOLD')
 P,S,cfg=trace();S,T=bind(P,S,cfg,p)
 S.marker(p,'binding.private.json',cfg);S.marker(p,'prelock.private.json',prelock(cfg))
 out={'status':'PRELOCKED_ONE_NEW_USDM_SOURCE_ONLY','identity_verified':True,'linear_usdt_perpetual':True,'excludes_prior_tls_and_existing':True,'local_file_age_within_2h':True,'persisted_receipt_mono':'ABSENT','current_market_status':'UNKNOWN','market_requests':0,'source_connections':0,'market_values_output':0,'source_time_values_output':0,'data_hashes_output':0,'economic_calculations':0,'real_orders':0,'formal_qualification':'NOT_EVALUATED'}
 S.marker(p,'prepare-technical.json',out);return out
def live():
 p=root();P,S,cfg=trace();need(private(p/'binding.private.json')==cfg and private(p/'prelock.private.json')==prelock(cfg),'PRIVATE_BINDING')
 need(private(p/'start-authorized.json')=={'status':'OWNER_AUTHORIZED_ONE_NEW_USDM_SOURCE_ONLY','lane':'lane-003','service_code_sha256':sha(Path(__file__))},'AUTH')
 db=p/'live.sqlite';need(db.exists() or freshness(),'DIRECTORY_AGE_HOLD')
 need(not urllib.request.getproxies() and S.websocket.__version__=='1.9.2','NETWORK_ENV')
 S,T=bind(P,S,cfg,p);fd=S.lock(p);ws=None;log=p/'transport-failures-technical.jsonl'
 try:
  if not S.guarded(p,db,S.SCOPE):return S.persist_permanent(p,'JOURNAL_HOLD')
  if not db.exists():S.J.init(db,S.SCOPE,S.CAPACITY)
  S.websocket.enableTrace(False)
  try:
   ws=T.connect(S.SOURCE,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
   need(ws.connected and ws.getstatus()==101,'CONNECT')
   cn=time.monotonic_ns();cw=time.time_ns()
   reason=S.consume_session(p,db,T.Feed(ws,log),S.technical_consumer,cn,cw,cn+S.ROTATE_SECONDS*10**9)
  except Exception as e:
   reason=T.classify(e)
   if not isinstance(e,T.ReceiveOutcome):
    try:T.record_failure(log,reason,T.cls(e))
    except Exception:reason='DURABILITY_UNKNOWN'
  if ws is not None:
   try:ws.shutdown()
   except Exception:reason='DURABILITY_UNKNOWN'
  if reason in S.TRANSIENT:return S.EXIT_TRANSIENT
  return S.persist_permanent(p,reason if reason in S.PERMANENT else 'LOCAL_PREPARATION')
 finally:os.close(fd)
if __name__=='__main__':
 os.umask(0o077)
 try:
  if sys.argv[1:]==['prepare']:print(json.dumps(prepare(),sort_keys=True))
  elif sys.argv[1:]==['run']:sys.exit(live())
  else:raise ValueError('MODE')
 except Exception:print(json.dumps({'status':'HOLD_LOCAL_PREPARATION_OR_RUN','market_values_output':0,'real_orders':0}));sys.exit(78)

