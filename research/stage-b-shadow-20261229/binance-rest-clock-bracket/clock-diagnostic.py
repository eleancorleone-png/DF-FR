"""One official public REST server-clock diagnostic; no market data, no trading."""
import os,sys,time,ssl,stat,json,hashlib,urllib.request,urllib.error
from pathlib import Path
R=Path('/home/northstarlab/df-fr-binance-rest-clock-diagnostic-20261229-private')
URL='https://data-api.binance.vision/api/v3/time'
SCOPE='ONE_PUBLIC_REST_SERVER_CLOCK_BRACKET_DIAGNOSTIC_ONLY_NOT_WS_CLOCK_AUTHORITY'
Q=1_000_000 # +/-1ms conservative timestamp quantization
WALL_MONO_TOL=5_000_000
MAX_RTT=2_000_000_000
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kw):return None
def need(x):
 if not x:raise ValueError('CONTRACT')
def sample():
 a=time.monotonic_ns();w=time.time_ns();b=time.monotonic_ns()
 return a,w,b
def classify(x,y,s):
 a,u,b=x;c,v,d=y
 need(a<=b<=c<=d and type(s) is int and 1_000_000_000_000<=s<10_000_000_000_000)
 low_elapsed=c-b;high_elapsed=d-a;wall=v-u
 stable=wall>=0 and low_elapsed-WALL_MONO_TOL<=wall<=high_elapsed+WALL_MONO_TOL
 usable=bool(stable and high_elapsed<=MAX_RTT)
 # No symmetry assumption. Server timestamp must be produced during transaction
 # (documented current server time), +/-1ms encoding uncertainty. REST host only.
 lo=s*Q-v-Q;hi=s*Q-u+Q
 width=hi-lo
 category=('LE_100MS' if width<=100*Q else 'LE_250MS' if width<=250*Q else 'LE_1000MS' if width<=1000*Q else 'GT_1000MS') if stable else 'UNUSABLE_CLOCK_BRACKET'
 return {'monotonic_rtt_available':True,'wall_monotonic_bracket_consistent':bool(stable),'rtt_bracket_usable':usable,
  'source_offset_interval_contains_zero':bool(lo<=0<=hi) if usable else None,
  'source_clock_ahead_strict_bound':bool(lo>0) if usable else None,'source_clock_behind_strict_bound':bool(hi<0) if usable else None,
  'interval_width_category':category}
def controls():
 epoch=1_700_000_000_000;x=(0,epoch*Q,100);y=(30*Q,(epoch+30)*Q,30*Q+100)
 z=classify(x,y,epoch+15);need(z['source_offset_interval_contains_zero'] and z['rtt_bracket_usable'] and z['interval_width_category']=='LE_100MS')
 a=classify(x,y,epoch+100);need(a['source_clock_ahead_strict_bound'] and not a['source_offset_interval_contains_zero'])
 b=classify(x,y,epoch-100);need(b['source_clock_behind_strict_bound'] and not b['source_offset_interval_contains_zero'])
 j=classify(x,(30*Q,(epoch+100)*Q,30*Q+100),epoch+15);need(not j['wall_monotonic_bracket_consistent'] and j['source_offset_interval_contains_zero'] is None)
 wide=classify(x,(1500*Q,(epoch+1500)*Q,1500*Q+100),epoch+750);need(wide['interval_width_category']=='GT_1000MS' and wide['rtt_bracket_usable'])
 long=classify(x,(2500*Q,(epoch+2500)*Q,2500*Q+100),epoch+1000);need(not long['rtt_bracket_usable'] and long['source_offset_interval_contains_zero'] is None)
 edge=classify(x,y,epoch-1);need(edge['source_offset_interval_contains_zero'])
 try:classify(y,x,epoch+5)
 except ValueError:pass
 else:raise AssertionError('CONTROL')
 return 8
def exclusive(path,obj):
 with path.open('x') as f:json.dump(obj,f,allow_nan=False,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 need(stat.S_IMODE(path.stat().st_mode)==0o600)
def main():
 os.umask(0o077);R.mkdir(mode=0o700,exist_ok=False);need(not urllib.request.getproxies())
 tests=controls()
 code_sha=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
 protocol={'schema':'DF-FR.BINANCE.REST.CLOCK.LOCAL.BRACKET.v1','scope':SCOPE,'endpoint':URL,'max_gets':1,'timeout_seconds':12,'prelocked_local_utc_ns':time.time_ns(),'code_sha256':code_sha,'encoding_uncertainty_ms':1,'wall_vs_monotonic_tolerance_ms':5,'max_usable_rtt_ms':2000,'interval_width_categories_ms':[100,250,1000],'no_redirect':True,'no_retry':True,'no_credentials':True,'no_raw_server_time_persisted_or_output':True,'no_market_data':True,'no_ws':True,'no_timestamp_modification':True}
 exclusive(R/'protocol.json',protocol)
 out={'status':'HOLD_ONE_CLOCK_DIAGNOSTIC','scope':SCOPE,'requests_attempted':0,'request_success':False,'rtt_bracket_usable':False,'monotonic_rtt_available':False,'wall_monotonic_bracket_consistent':False,'source_offset_interval_contains_zero':None,'source_clock_ahead_strict_bound':None,'source_clock_behind_strict_bound':None,'interval_width_category':'UNAVAILABLE','ws_event_clock_equivalence':'NOT_ESTABLISHED','calibration_authority':'NOT_GRANTED','synthetic_checks':tests,'source_values_output':0,'source_values_persisted':0,'market_data_requests':0,'real_orders':0,'ws_connections':0,'new_paid_cost':0}
 try:
  op=urllib.request.build_opener(NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
  request=urllib.request.Request(URL,headers={'Accept':'application/json','Cache-Control':'no-cache, no-store','User-Agent':'DF-FR-Local-Clock-Diagnostic/1.0'},method='GET')
  out['requests_attempted']=1
  x=sample()
  with op.open(request,timeout=12) as resp:
   out['http']=resp.status
   need(resp.status==200 and resp.geturl()==URL)
   body=resp.read(2049);y=sample()
   age=resp.headers.get('Age');need(age is None or age=='0')
  need(0<len(body)<=2048)
  def strict_pairs(p):
   d=dict(p);need(len(d)==len(p));return d
  obj=json.loads(body,object_pairs_hook=strict_pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('NONFINITE')))
  need(type(obj) is dict and set(obj)=={'serverTime'} and type(obj['serverTime']) is int)
  out.update(classify(x,y,obj['serverTime']))
  out['request_success']=True;out['status']='PASS_SINGLE_REST_CLOCK_BRACKET_TECHNICAL_ONLY' if out['rtt_bracket_usable'] else 'HOLD_UNUSABLE_REST_CLOCK_BRACKET_NO_RETRY'
 except urllib.error.HTTPError as e:
  out['http']=e.code;out['status']='HOLD_PUBLIC_TIME_HTTP_REJECTION_NO_RETRY'
 except Exception:
  out['status']='HOLD_PUBLIC_TIME_NETWORK_OR_CONTRACT_NO_RETRY'
 exclusive(R/'technical-receipt.json',out);print(json.dumps(out,sort_keys=True))
if __name__=='__main__':
 try:main()
 except Exception:
  print(json.dumps({'status':'HOLD_LOCAL_CLOCK_PREPARATION_NO_RETRY','market_data_requests':0,'ws_connections':0,'real_orders':0,'source_values_output':0}));raise SystemExit(1) from None
