"""Read-only local independent verification of exposed preheat state; safe counts/booleans only."""
import sys,json,hashlib,stat,re,time,urllib.parse
from pathlib import Path
from fractions import Fraction
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent
Q=Fraction
DAY=86400000
N=0
def ck(v):
 global N
 if not v:raise ValueError('CHECK_FAILED')
 N+=1
def obj(n):
 p=R/n;ck(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600)
 return json.loads(p.read_bytes())
def pin(p,h):ck(hashlib.sha256(p.read_bytes()).hexdigest()==h)
def main():
 ck(stat.S_IMODE(R.stat().st_mode)==0o700)
 # compare source pins only; no digest of real input or result is externally emitted
 pin(R/'warmup-entry.py','cc1048914a3a8f41f64918777cac4c6d315cbeee1d9c34fec6b500923d814c67')
 pin(R/'protocol.json','fd0ff27f809bdab91fa3bffaa1587e5cfbf68bdc17e16637f0d87c95d6cc09fd')
 pin(R/'mock-technical.json','49875a37f15370c7735a196e3f0e0672a0ba563c5ba12fbb502ef95aca2d3299')
 pin(R/'preflight-technical.json','ff7467c80b337944b3da84b6f4513ca8aafd5ae296ca5d026b114e66d35e9ad6')
 pin(R.parent/'df-fr-daily-prototype-material-20261229-private/daily-warmup.py','384f40dc62e046b2372dc8e4707e99498b8a02292f00ba359800894f7a5e9118')
 b=obj('binding.private.json');lock=obj('private-lock.json');pin(R/'binding.private.json',lock['binding_sha256'])
 # Actual original binding was checked against preexisting identity metadata in cold review.
 ck(b['source_id']=='BINANCE.SPOT.PUBLIC' and b['product']=='SPOT' and b['quote_asset']=='USDT' and b['symbol']==b['base_asset']+'USDT' and b['base_asset'] not in ('BTC','ETH','SOL'))
 ck(b['timeframe_seconds']==86400 and b['fixed_days']==60 and b['scope']=='HISTORICAL_PREHEAT_ONLY_NOT_INDEPENDENT')
 a=b['warmup_start_ms'];z=b['warmup_end_exclusive_ms']
 ck(type(a)is int and type(z)is int and a%DAY==z%DAY==0 and z-a==60*DAY and time.time_ns()//1000000-z>6*3600000)
 auth=obj('authorization.json');reserved=obj('attempt-reservation.json');lk=obj('lock.json')
 ck(auth=={'scope':'ONE_DAILY_PUBLIC_PREHEAT_GET_ONLY',**{k:lk[k] for k in ('code_sha256','protocol_sha256','mock_sha256','preflight_sha256')}})
 ck(reserved=={'scope':auth['scope'],'one_shot':True,'network_before_reservation':0})
 rec=obj('request-receipt.private.json')
 ck(type(rec['received_mono_ns']) is int and rec['received_mono_ns']>0 and rec['scope']=='LOCAL_PREHEAT_ONLY')
 u=urllib.parse.urlsplit(rec['request_url']);params=urllib.parse.parse_qs(u.query)
 ck((u.scheme,u.netloc,u.path)==('https','data-api.binance.vision','/api/v3/klines'))
 ck(params=={'symbol':[b['symbol']],'interval':['1d'],'startTime':[str(a)],'endTime':[str(z-1)],'timeZone':['0'],'limit':['60']})
 rows=obj('daily-klines.private.json');st=obj('warmup-state.private.json');tech=obj('technical.json')
 ck((R/'daily-klines.private.json').stat().st_size<=1048576)
 ck(type(rows)is list and len(rows)==60)
 nums=[]
 for i,row in enumerate(rows):
  ck(type(row)is list and len(row)==12)
  ck(type(row[0])is int and type(row[6])is int and row[0]==a+i*DAY and row[6]==a+(i+1)*DAY-1 and row[6]<z)
  vs=[row[j] for j in (1,2,3,4,5,7,9,10)]
  ck(all(type(v)is str and 1<=len(v)<=64 and re.fullmatch(r'(?:0|[1-9][0-9]*)(?:\.[0-9]+)?',v) for v in vs))
  o,h,l,c,v,q,t,tq=map(Q,vs)
  ck(0<l<=min(o,c)<=max(o,c)<=h and 0<=t<=v and 0<=tq<=q and type(row[8])is int and row[8]>=0)
  nums.append((o,h,l,c))
 # Independent exact-rational state recurrence; no financial return or decision computed.
 prev=None;trs=[];atr=upper=lower=None;direction=1;breakout=0
 highs=[];lows=[]
 for _,h,l,c in nums:
  tr=h-l if prev is None else max(h-l,abs(h-prev),abs(l-prev))
  if atr is None:
   trs.append(tr)
   if len(trs)==10:
    atr=sum(trs,Q(0))/10;upper=(h+l)/2+3*atr;lower=(h+l)/2-3*atr;trs=[]
  else:
   atr=(9*atr+tr)/10
   hi=(h+l)/2+3*atr;lo=(h+l)/2-3*atr
   if hi<upper or prev>upper:upper=hi
   if lo>lower or prev<lower:lower=lo
   if direction==1 and c>upper:direction=-1
   elif direction==-1 and c<lower:direction=1
  if len(highs)==20:
   if c>max(highs):breakout=1
   elif c<min(lows):breakout=0
  highs=(highs+[h])[-20:];lows=(lows+[l])[-20:];prev=c
 for k,v in {'atr':atr,'upper':upper,'lower':lower,'prior_close':prev}.items():ck(Q(st[k])==v)
 ck(list(map(Q,st['highs']))==highs and list(map(Q,st['lows']))==lows)
 ck(st['direction']==direction and st['breakout']==breakout and st['atr_seed']==[])
 ck(st['last_open_ms']==z-DAY and st['last_receive_mono_ns'] is None)
 ck(st['count']==st['warmup_count']==60 and st['observed_count']==0 and st['formal_qualification']=='NOT_EVALUATED')
 ck(st['binding']=={'source_id':b['source_id'],'symbol':b['symbol'],'timeframe_seconds':86400,'warmup_start_open_ms':a,'warmup_end_exclusive_ms':z,'observation_session_start_mono_ns':rec['received_mono_ns']})
 ck(tech['status']=='PASS_LOCAL_DAILY_PREHEAT_STATE_ONLY' and tech['requests']==1 and tech['warmup_bars']==60 and tech['state_ready'] and tech['observed_count']==0)
 ck(tech['scope']=='LOCAL_EXPOSED_PREHEAT_ONLY' and tech['economic_scoring'] is False and tech['formal_qualification']=='NOT_EVALUATED' and tech['independent_financial_evidence']=='NOT_ESTABLISHED' and tech['actual_live_service_consumption']=='NOT_CONNECTED')
 ck(all(tech[k]==0 for k in ('data_hashes_output','economic_values_output','market_values_output','source_time_values_output','new_ws_connections','real_orders')))
 return {'status':'PASS_INDEPENDENT_LOCAL_PREHEAT_STATE_ONLY','checks':N,'complete_closed_utc_rows':len(rows),'independent_exact_state_match':True,'source_identity_bound':True,'actual_request_receipt_count':1,'observed_count':0,'actual_live_service_consumption':'NOT_CONNECTED','market_requests_this_review':0,'raw_market_values_output':0,'source_time_values_output':0,'data_hashes_output':0,'economic_values_output':0,'economic_scoring':False,'real_orders':0,'formal_qualification':'NOT_EVALUATED'}
if __name__=='__main__':
 try: print(json.dumps(main(),sort_keys=True))
 except Exception:print(json.dumps({'status':'HOLD_INDEPENDENT_CHECK','checks_before_failure':N,'raw_market_values_output':0,'economic_values_output':0}));sys.exit(1)

