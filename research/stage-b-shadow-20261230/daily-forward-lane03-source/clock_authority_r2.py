"""One official public venue-time lower-bound witness for fixed historic warmup only.
No market order, credentials, clock correction, absolute synchronization or retries.
"""
import os,sys,stat,json,time,ssl,urllib.request,email.utils,hashlib,fcntl,signal
from pathlib import Path
BASE='https://data-api.binance.vision/api/v3/time'
MAX_BYTES=4096;MAX_SECONDS=10
def need(ok,msg):
 if not ok:raise ValueError(msg)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def parse(raw,headers,first):
 need(type(raw)is bytes and 0<len(raw)<=MAX_BYTES,'TIME_RESPONSE_SIZE')
 def pairs(xs):
  o=dict(xs);need(len(o)==len(xs),'DUPLICATE_FIELD');return o
 x=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda z:(_ for _ in ()).throw(ValueError('NONFINITE')))
 need(type(x)is dict and set(x)=={'serverTime'} and type(x['serverTime'])is int and first<=x['serverTime']<first+300000,'VENUE_TIME_BOUND')
 # Explicit positive Age, stale warnings or cached HIT are rejected; no-cache request is mandatory.
 # The boundary remains conditional on authentic official current response semantics and no backward
 # venue-clock step before the immediately following history request. This is not absolute sync.
 need(headers.get('Age','0')=='0' and not headers.get('Warning') and 'HIT' not in headers.get('X-Cache','').upper() and 'HIT' not in headers.get('CF-Cache-Status','').upper(),'CACHED_OR_STALE')
 return x['serverTime']
def authority(q,raw,headers,send,rx,commit,first):
 v=parse(raw,headers,first)
 need(first+120000<=send[0]<=rx[0]<=commit[0]<first+300000 and send[1]<rx[1]<commit[1] and rx[1]-send[1]<=MAX_SECONDS*10**9,'LOCAL_TIME_REQUEST_ORDER')
 # Expire by both the local scheduled end and monotonic elapsed; current boot separately verified.
 end=commit[1]+(first+300000-commit[0])*10**6
 return {'status':'INDEPENDENT_NATIVE_HISTORY_CLOSURE_TIME_WITNESS','source_epoch':q['source_epoch'],'boot_id':q['boot_id'],'valid_from_mono_ns':commit[1],'valid_until_mono_ns':end,'venue_time_lower_bound_ms':v}
def verify(root,q,first,s,at_mono=None,at_wall=None):
 need(s.digest(Path(__file__).read_bytes())==q['clock_code_sha256'],'CLOCK_CODE_LOCK')
 need(not (root/'terminal-hold.json').exists(),'TERMINAL_HOLD')
 r=s.read(root/'clock-receipt.private.json');a=s.read(root/'history-closure-authority.private.json')
 raw=(root/'clock-source.private.bin').read_bytes()
 need(r['schema']=='ONE_VENUE_TIME_HISTORY_BOUND_ONLY' and r['boot_id']==q['boot_id']==s.boot() and r['source_epoch']==q['source_epoch'] and r['cohort_lock_sha256']==s.digest((root/'cohort-lock.private.json').read_bytes()) and r['raw_sha256']==digest(raw),'CLOCK_RECEIPT_BINDING')
 need(s.read(root/'clock-authorization.json')=={'scope':'ONE_NEW_DAILY_SOURCE_STAGE_ONLY','stage':'clock','cohort_lock_sha256':r['cohort_lock_sha256'],'source_code_sha256':q['source_code_sha256']} and s.read(root/'clock-reservation.json')=={'scope':'clock','max_requests':1},'CLOCK_REQUEST_AUTHORITY')
 need(s.read(root/'clock-final-witness.private.json')=={'status':'FINAL_CLOCK_COMMIT','receipt_sha256':s.digest((root/'clock-receipt.private.json').read_bytes()),'authority_sha256':s.digest((root/'history-closure-authority.private.json').read_bytes())},'CLOCK_FINAL_WITNESS')
 need(r['request_url']==BASE and r['request_cache_control']=='no-cache, no-store' and r['http_status']==200,'CLOCK_ROUTE')
 need((at_mono is None)==(at_wall is None),'CLOCK_VERIFY_MODE')
 m=time.monotonic_ns() if at_mono is None else at_mono;w=s.wall() if at_wall is None else at_wall
 need(type(m)is int and type(w)is int and a==authority(q,raw,r['headers'],r['send'],r['receive'],r['commit'],first) and a['valid_from_mono_ns']<=m<a['valid_until_mono_ns'] and first+120000<=w<first+300000 and r['commit'][0]<=w,'CLOCK_PROOF_EXPIRED_OR_MISMATCH')
 return a
def actual(root,q,s):
 need(s.digest(Path(__file__).read_bytes())==q['clock_code_sha256'],'CLOCK_CODE_LOCK')
 need(s.FIRST+120000<=s.wall()<s.FIRST+300000 and not urllib.request.getproxies(),'CLOCK_WINDOW_OR_NETWORK')
 sys.path.insert(0,str(s.P));w=s.load(s.W,'fixed_clock_https_transport_dependencies')
 opener=urllib.request.build_opener(w.NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
 req=urllib.request.Request(BASE,headers={'Accept':'application/json','Cache-Control':'no-cache, no-store','Pragma':'no-cache','User-Agent':'DF-FR-Background-Research-Time-Witness/1.0'},method='GET')
 s.marker(root,'clock',q)
 def alarm(*_):raise TimeoutError('CLOCK_TIMEOUT')
 signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,MAX_SECONDS)
 try:
  sent=s.clocks()
  with opener.open(req,timeout=MAX_SECONDS) as f:
   need(f.status==200 and f.geturl()==BASE,'HTTP_OR_REDIRECT')
   headers={k:f.headers[k] for k in ('Age','Warning','X-Cache','CF-Cache-Status','Date','Cache-Control') if f.headers[k] is not None}
   raw=f.read(MAX_BYTES+1)
  rx=s.clocks()
 finally:signal.setitimer(signal.ITIMER_REAL,0)
 need(s.boot()==q['boot_id'],'BOOT_CHANGED')
 parse(raw,headers,s.FIRST)
 s.write(root/'clock-source.private.bin',raw);co=s.clocks();a=authority(q,raw,headers,sent,rx,co,s.FIRST)
 r={'schema':'ONE_VENUE_TIME_HISTORY_BOUND_ONLY','cohort_lock_sha256':s.digest((root/'cohort-lock.private.json').read_bytes()),'source_epoch':q['source_epoch'],'boot_id':q['boot_id'],'request_url':BASE,'request_cache_control':'no-cache, no-store','http_status':200,'headers':headers,'send':sent,'receive':rx,'commit':co,'raw_sha256':digest(raw)}
 s.save(root/'clock-receipt.private.json',r);s.save(root/'history-closure-authority.private.json',a)
 s.save(root/'clock-final-witness.private.json',{'status':'FINAL_CLOCK_COMMIT','receipt_sha256':s.digest((root/'clock-receipt.private.json').read_bytes()),'authority_sha256':s.digest((root/'history-closure-authority.private.json').read_bytes())})
 verify(root,q,s.FIRST,s)
 s.save(root/'clock-technical.json',{'status':'PASS_REPORTED_VENUE_TIME_LOWER_BOUND_HISTORY_ONLY','requests':1,'boot_unchanged':True,'no_explicit_cache_stale_indication':True,'absolute_clock':'HOLD','market_values_output':0,'real_orders':0})
 verify(root,q,s.FIRST,s)
