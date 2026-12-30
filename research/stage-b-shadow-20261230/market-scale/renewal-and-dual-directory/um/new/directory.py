"""Actual bounded dual full-directory capture candidate. No network on import.
Raw response/receipts/prelock/identity hashes private on D. No live WS runner.
Separate from synthetic UM route proof; future live admission requires cold proof.
"""
import os,sys,json,time,ssl,signal,stat,hashlib,urllib.request,urllib.error,importlib.util,fcntl,unicodedata,types
from pathlib import Path
from decimal import InvalidOperation
H=Path.home();R=Path(__file__).resolve().parent
UM=H/'df-fr-market-scale-um-contract-r1b-20261230-private/um-contract.py'
SP=H/'df-fr-market-scale-combined-spot-service-r2-20261230-private/persistent.py'
SN=H/'df-fr-universe-public-snapshot-20261229-private/snapshot.py'
PIN={UM:'aa7ce1d8dd8d629f60acf2992b296734a9b6e0d97b547c0990158bc0b2197da5',SP:'9543684f8059681914a0a7708b2e521e715f318438e88fce49e16e1edc0789d6',SN:'a937f46298e5f1fb2c6c2630ee8c223e08bd7d9bcf1dd83aa50bb6bc76142051'}
UM_GET='https://fapi.binance.com/fapi/v1/exchangeInfo';CM_GET='https://dapi.binance.com/dapi/v1/exchangeInfo'
MAX_BYTES=16*1024*1024;MAX_SECONDS=25;PAIR_SPAN=60*10**9;AGE=600*10**9;CAP=10
SCOPE='OWNER_AUTHORIZED_TWO_INDEPENDENT_FULL_UM_CM_DIRECTORY_GETS_ONLY'
def need(x,c='LOCAL_PREPARATION'):
 if not x:raise ValueError(c)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def boot():return Path('/proc/sys/kernel/random/boot_id').read_text().strip()
def load(n,p):
 need(p.is_file() and not p.is_symlink() and sha(p)==PIN[p],'SOURCE_PIN')
 spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m);return m
def modules():
 u=load('um_actual_pure_contract',UM);p,s,S,B=u.modules()
 sp=load('spot_existing_source_census',SP);c=sp.original();P,T,SS,J,BB,M=c.modules()
 sys.path.insert(0,str(SN.parent))
 try:snap=load('actual_full_directory_transport',SN)
 finally:sys.path.pop(0)
 return u,p,s,S,sp,c,P,snap
def auth():return {'scope':SCOPE,'code_sha256':sha(Path(__file__)),'pins':{str(p):h for p,h in PIN.items()},'endpoints':[UM_GET,CM_GET],'request_budget':2,'max_seconds_per_request':MAX_SECONDS,'max_bytes_per_response':MAX_BYTES,'no_retry':True,'directory_only':True}
def strict_dir(p):need(p.is_dir() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o700,'PRIVATE_ROOT')
def private(p):
 need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE_INPUT')
 return json.loads(p.read_bytes())
def save(p,raw):
 strict_dir(p.parent)
 b=raw if type(raw)is bytes else (json.dumps(raw,sort_keys=True,allow_nan=False)+'\n').encode()
 fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 fd=os.open(p.parent,os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
 return hashlib.sha256(b).hexdigest()
def collect_exclusions(sp,c,P):
 # Exact existing source identity census, plus old/active/HOLD Spot fences,
 # known old single-source identities and all known cross-product bases.
 pins=sp.identity_census(c,P,set());excluded=set(c.prior_exclusion(P))
 for path in pins:
  row=c.private(Path(path))
  if type(row.get('symbols'))is list:excluded.update(q[:-4] for q in row['symbols'])
  else:excluded.add(row.get('identity',row)['base_asset'])
 return pins,excluded
def exact_fetch(snap,url):
 # Fixed endpoint/method, no proxy, redirect, credentials or retry.
 need(url in (UM_GET,CM_GET),'ENDPOINT')
 need(not urllib.request.getproxies(),'CONFIGURED_PROXY_NOT_USED')
 opener=urllib.request.build_opener(snap.NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
 req=urllib.request.Request(url,headers={'Accept':'application/json','Accept-Encoding':'identity','User-Agent':'DF-FR-Public-Research-Snapshot/1.0'},method='GET')
 signal.signal(signal.SIGALRM,snap.alarm);signal.setitimer(signal.ITIMER_REAL,MAX_SECONDS)
 try:
  with opener.open(req,timeout=MAX_SECONDS) as f:
   need(f.status==200 and f.geturl()==url,'HTTP_OR_REDIRECT')
   need(f.headers.get_content_type()=='application/json' and f.headers.get('Content-Encoding','identity').lower() in ('','identity'),'CONTENT_TYPE_OR_ENCODING')
   cl=f.headers.get('Content-Length');need(cl is None or cl.isdecimal() and 0<int(cl)<=MAX_BYTES,'RESPONSE_SIZE')
   raw=f.read(MAX_BYTES+1)
   em,ew=time.monotonic_ns(),time.time_ns()
   need(0<len(raw)<=MAX_BYTES and (cl is None or len(raw)==int(cl)),'RESPONSE_SIZE_OR_TRUNCATION')
  return raw,em,ew
 finally:signal.setitimer(signal.ITIMER_REAL,0)
def stamp_valid(x,role,url,epoch,boot_id,raw):
 return (type(x)is dict and x.get('schema')=='DF_FR_ACTUAL_DIRECTORY_RECEIPT_V1' and x.get('scope')=='ACTUAL_HTTP_COMPLETE_RESPONSE_ONLY' and x.get('role')==role and x.get('endpoint')==url and x.get('epoch')==epoch and x.get('boot')==boot_id and x.get('http_status')==200 and x.get('complete_unfiltered_response') is True and x.get('raw_sha256')==hashlib.sha256(raw).hexdigest() and x.get('raw_bytes')==len(raw) and 0<len(raw)<=MAX_BYTES and all(type(x.get(k))is int for k in ('start_mono','end_mono','start_wall','end_wall')) and 0<=x['start_mono']<x['end_mono'] and 0<=x['start_wall']<x['end_wall'] and x['end_mono']-x['start_mono']<=MAX_SECONDS*10**9 and x['end_wall']-x['start_wall']<=MAX_SECONDS*10**9)
def pair_valid(a,b,ur,cr,epoch,boot_id,now_mono,now_wall):
 return (stamp_valid(a,'UM',UM_GET,epoch,boot_id,ur) and stamp_valid(b,'CM',CM_GET,epoch,boot_id,cr) and a['end_mono']<b['start_mono'] and a['end_wall']<b['start_wall'] and b['end_mono']-a['start_mono']<=PAIR_SPAN and b['end_wall']-a['start_wall']<=PAIR_SPAN and type(now_mono)is int and type(now_wall)is int and all(0<=now_mono-x['end_mono']<=AGE and 0<=now_wall-x['end_wall']<=AGE for x in (a,b)))
class FullDirectorySymbol:
 @staticmethod
 def fullmatch(value):
  if type(value)is not str or not 0<len(value)<=96:return False
  try:raw=value.encode('utf-8','strict')
  except UnicodeError:return False
  return 0<len(raw)<=384 and not any(unicodedata.category(x).startswith('C') for x in value)
def full_symbols(u,S,raw,role):
 # Only directory membership lexical rule changes. Preserve exact Unicode
 # codepoints and full identity, role, duplicate, contract metadata checks.
 # No normalization, transliteration or deletion; ASCII planner unchanged.
 lexical=types.SimpleNamespace(SYM=FullDirectorySymbol,finite=S.finite)
 return u.all_symbols(raw,role,lexical)
def select(u,p,s,S,ur,cr,excluded,budget=CAP):
 # Fixed shared pure metadata validators, no synthetic stamp relabeling.
 um=u.full_raw(ur);cm=u.full_raw(cr)
 us=full_symbols(u,S,um,'UM');cs=full_symbols(u,S,cm,'CM')
 eligible=[];configs={}
 for i in S.catalog('UM',um['symbols'],0):
  if not i.eligible or i.product!='USDM_PERPETUAL' or i.base in excluded or i.symbol not in us or i.symbol in cs:continue
  x={'venue':'BINANCE','product':'USDM_PERPETUAL','symbol':i.symbol,'base_asset':i.base,'quote_asset':i.quote,'settle_asset':i.settlement,'contract_family':'LINEAR','source_id':'BINANCE.USDM.PUBLIC','asset_key':None}
  mid=p.digest({k:x[k]for k in sorted(x) if k not in ('source_id','asset_key')})
  shaped={'USDM_PERPETUAL':{'schema':'df-fr/research-universe-proposals/v1','selected_market_ids':[mid],'rows':[{'market_id':mid,'identity':x,'disposition':'RESEARCH_OBSERVATION_PROPOSAL_ONLY','execution_authorized':False,'formal_qualification':'NOT_EVALUATED','compatible_material_ids':[]}]}}
  try:cfg=p.source_config(shaped,um,s.D.positive)
  except (ValueError,KeyError,TypeError,InvalidOperation):continue
  eligible.append(i);configs[i.symbol]=cfg
 plans,defer=S.plan(eligible,budget,budget)
 need(len(plans)==1 and 1<len(plans[0][1])<=budget,'NO_COMPATIBLE_BATCH')
 return [configs[i.symbol]for i in plans[0][1]],len(us),len(cs),len(eligible),len(us&cs),sum(not S.SYM.fullmatch(q) for q in us),sum(not S.SYM.fullmatch(q) for q in cs)
def capture_one(snap,role,url,epoch,boot_id):
 sm,sw=time.monotonic_ns(),time.time_ns()
 raw,em,ew=exact_fetch(snap,url)
 need(boot()==boot_id,'BOOT_CHANGED')
 # Parse before receipt; actual accepted response remains private even if later
 # metadata validation fails. The receipt proves complete HTTP body, not
 # omniscient exchange completeness or permission to execute/trade.
 digest=save(R/(role+'-raw.private.json'),raw)
 stamp={'schema':'DF_FR_ACTUAL_DIRECTORY_RECEIPT_V1','scope':'ACTUAL_HTTP_COMPLETE_RESPONSE_ONLY','role':role,'endpoint':url,'epoch':epoch,'boot':boot_id,'start_mono':sm,'end_mono':em,'start_wall':sw,'end_wall':ew,'http_status':200,'complete_unfiltered_response':True,'raw_sha256':digest,'raw_bytes':len(raw)}
 need(stamp_valid(stamp,role,url,epoch,boot_id,raw),'DIRECTORY_RECEIPT')
 save(R/(role+'-receipt.private.json'),stamp)
 return raw,stamp
def reason(e):
 if isinstance(e,urllib.error.HTTPError):return 'HTTP_'+str(e.code) if e.code in (403,451,429,418) else 'HTTP_REJECTED'
 if isinstance(e,TimeoutError) or type(e).__name__=='Deadline':return 'TIMEOUT'
 if type(e)is ValueError and str(e) in ('ENDPOINT','CONFIGURED_PROXY_NOT_USED','HTTP_OR_REDIRECT','CONTENT_TYPE_OR_ENCODING','RESPONSE_SIZE','RESPONSE_SIZE_OR_TRUNCATION','DIRECTORY_RECEIPT','BOOT_CHANGED','DIRECTORY_PAIR','SOURCE_EXCLUSIONS_CHANGED','NO_COMPATIBLE_BATCH'):return str(e)
 return 'LOCAL_SCHEMA_OR_PUBLIC_NETWORK_TLS_HOLD'
def run():
 strict_dir(R);need(private(R/'directory-authorized.json')==auth(),'AUTH')
 need(not urllib.request.getproxies(),'CONFIGURED_PROXY_NOT_USED');u,p,s,S,sp,c,P,snap=modules()
 pre_pins,pre_ex=collect_exclusions(sp,c,P)
 # Reservation always before first request; one unique attempt per role.
 save(R/'directory-attempt.json',{'scope':SCOPE,'request_budget':2,'no_retry':True})
 boot_id=boot();epoch='LOCAL-DUAL-DIRECTORY-'+str(time.monotonic_ns())
 requests=0
 try:
  requests+=1;ur,a=capture_one(snap,'UM',UM_GET,epoch,boot_id)
  # First source malformed/incomplete: do not make second GET.
  full_symbols(u,S,u.full_raw(ur),'UM')
  requests+=1;cr,b=capture_one(snap,'CM',CM_GET,epoch,boot_id)
  need(pair_valid(a,b,ur,cr,epoch,boot(),time.monotonic_ns(),time.time_ns()),'DIRECTORY_PAIR')
  post_pins,post_ex=collect_exclusions(sp,c,P)
  need(all(post_pins.get(k)==v for k,v in pre_pins.items()),'SOURCE_EXCLUSIONS_CHANGED')
  excluded=pre_ex|post_ex
  cfg,ut,ct,eligible,overlap,unsupported_um,unsupported_cm=select(u,p,s,S,ur,cr,excluded)
  need(pair_valid(a,b,ur,cr,epoch,boot(),time.monotonic_ns(),time.time_ns()),'DIRECTORY_PAIR')
  prelock={'scope':'ACTUAL_DUAL_DIRECTORY_METADATA_PRELOCK_ONLY_NO_WS','epoch':epoch,'boot':boot_id,'receipt_private_sha':{role:sha(R/(role+'-receipt.private.json')) for role in ('UM','CM')},'raw_private_sha':{'UM':a['raw_sha256'],'CM':b['raw_sha256']},'source_identity_pins_private':post_pins,'excluded_bases_private':sorted(excluded),'symbols':[x['identity']['symbol'] for x in cfg],'candidate_configs_private':cfg,'source_code_pins':auth()['pins'],'author_code_sha256':sha(Path(__file__)),'rank':'UNKNOWN','execution_authorized':False}
  save(R/'batch-prelock.private.json',prelock)
  out={'status':'PASS_ACTUAL_DUAL_FULL_DIRECTORY_PRELOCK_METADATA_ONLY','requests':requests,'um_directory_symbols':ut,'cm_directory_symbols':ct,'cross_product_symbol_overlap':overlap,'unsupported_non_ascii_or_encoding_um':unsupported_um,'unsupported_non_ascii_or_encoding_cm':unsupported_cm,'eligible_um_symbols':eligible,'selected':len(cfg),'rank':'UNKNOWN','local_raw_values_output':0,'market_identity_values_output':0,'data_hashes_output':0,'actual_connections':0,'real_orders':0,'live_qualification':'NOT_EVALUATED'}
 except Exception as e:
  out={'status':'HOLD_ACTUAL_DUAL_DIRECTORY_NO_RETRY','requests':requests,'reason':reason(e),'local_raw_values_output':0,'market_identity_values_output':0,'data_hashes_output':0,'actual_connections':0,'real_orders':0}
 save(R/'technical.json',out);return out
if __name__=='__main__':
 os.umask(0o077);sys.dont_write_bytecode=True
 try:
  need(sys.argv[1:]==['directory'],'MODE')
  out=run();print(json.dumps(out,sort_keys=True));sys.exit(0 if out['status'].startswith('PASS_') else 78)
 except Exception:print('HOLD_LOCAL_PREPARATION_OR_AUTH');sys.exit(78)
