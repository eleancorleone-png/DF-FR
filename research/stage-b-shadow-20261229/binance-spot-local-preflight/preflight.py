from pathlib import Path
import hashlib,os,stat,sys,json,importlib.util,urllib.request,urllib.error,ssl
from datetime import datetime,timezone
ROOT=Path('/home/northstarlab')
DEST=ROOT/'df-fr-binance-shadow-local-preflight-20261229-private'
SRC=ROOT/'df-fr-fkd-btc-sampling-local-20261229-private/sampling.py'
INPUT=ROOT/'df-fr-fkd-btc-1h-202003-202212-private'
URL='https://data-api.binance.vision/api/v3/exchangeInfo?symbol=SOLUSDT'
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**kw): return None
def emit(name,obj):
 with (DEST/name).open('x') as f: json.dump(obj,f,sort_keys=True,allow_nan=False); f.write('\n')
 assert stat.S_IMODE((DEST/name).stat().st_mode)==0o600
 print(json.dumps(obj,sort_keys=True))
def main():
 os.umask(0o077);sys.dont_write_bytecode=True;DEST.mkdir(mode=0o700,exist_ok=False)
 # Previously completed exposed historical segment, no market scoring or source export.
 p=importlib.util.spec_from_file_location('local_sampling',SRC);m=importlib.util.module_from_spec(p);p.loader.exec_module(m)
 stamp=lambda y,mo:int(datetime(y,mo,1,tzinfo=timezone.utc).timestamp())*1000
 a,b=stamp(2020,3),stamp(2020,4)
 try:
  hr,cr,bad=m.read_input(INPUT,(a,b))
  segs,gaps=m.segments(hr,cr,(a,b))
  assert all(seg[j+1][0]==seg[j][0]+m.BUCKET for seg in segs for j in range(len(seg)-1))
  assert sum(map(len,segs))==len(cr)
  # Missing source publication/receive time cannot be given causal authority.
  tech={'status':'PASS_LOCAL_EXPOSED_SPOT_SOURCE_CLOCK_ONLY','raw_time_unit':'ms','end_exclusive_clock_checked':True,'four_hour_identity_verified':True,'gaps_break_segments':True,'historical_first_availability':'UNKNOWN','decision_eligible':False,'virtual_execution':'HOLD_REAL_SCOPE_ADAPTER_ABSENT','source_redistribution':0,'economic_values_output':0,'derived_hashes_output':0,'history_market_requests':0,'real_orders':0}
  emit('offline-technical-receipt.json',tech)
 except Exception:
  emit('offline-technical-receipt.json',{'status':'HOLD_LOCAL_SOURCE_CONTRACT','economic_values_output':0,'derived_hashes_output':0,'history_market_requests':0,'real_orders':0})
 # One official public-only qualification metadata request, no retries and no redirect.
 # No proxy change or alternate host; if configured proxy exists refuse instead.
 oo={'status':'HOLD_METADATA','requests':0,'market_history_gets':0,'real_orders':0,'credentials_used':False,'response_body_exported':0,'numeric_rule_values_exported':0,'symbol':'SOLUSDT'}
 if urllib.request.getproxies():
  oo['reason']='CONFIGURED_PROXY_NOT_USED';emit('metadata-technical-receipt.json',oo);return
 try:
  op=urllib.request.build_opener(NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
  req=urllib.request.Request(URL,headers={'Accept':'application/json','User-Agent':'DF-FR-Local-Research-Preflight/1.0'},method='GET')
  oo['requests']=1
  with op.open(req,timeout=12) as response:
   oo['http']=response.status
   assert response.status==200 and response.geturl()==URL
   raw=response.read(256001);assert len(raw)<=256000
  body=json.loads(raw)
  syms=body.get('symbols');assert isinstance(syms,list) and len(syms)==1
  s=syms[0];assert s.get('symbol')=='SOLUSDT' and s.get('baseAsset')=='SOL' and s.get('quoteAsset')=='USDT'
  assert isinstance(s.get('filters'),list)
  f={x.get('filterType') for x in s['filters'] if isinstance(x,dict)}
  ok=s.get('status')=='TRADING' and s.get('isSpotTradingAllowed') is True and {'PRICE_FILTER','LOT_SIZE'}.issubset(f) and bool(f&{'MIN_NOTIONAL','NOTIONAL'})
  oo.update(status='PASS_PUBLIC_METADATA_ONLY' if ok else 'HOLD_MARKET_RULE_METADATA',single_symbol_match=True,spot_status_and_rule_fields_present=ok)
 except urllib.error.HTTPError as e:
  oo['http']=e.code;oo['reason']='HTTP_NOT_200_NO_RETRY'
 except Exception:
  oo['reason']='PUBLIC_METADATA_NETWORK_OR_CONTRACT_HOLD_NO_RETRY'
 emit('metadata-technical-receipt.json',oo)
if __name__=='__main__':
 try:main()
 except Exception:print(json.dumps({'status':'HOLD_LOCAL_PREPARATION','market_requests':'NOT_CONFIRMED','real_orders':0,'economic_values_output':0}));raise SystemExit(1) from None
