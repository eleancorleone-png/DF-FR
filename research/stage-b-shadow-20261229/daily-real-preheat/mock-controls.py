import importlib.util,json,copy,urllib.parse
from pathlib import Path
s=importlib.util.spec_from_file_location('warmup_entry',Path('warmup-entry.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
p=m.p
b={'source_id':'BINANCE.SPOT.PUBLIC','symbol':'SYNTESTUSDT','base_asset':'SYNTEST','product':'SPOT','quote_asset':'USDT','timeframe_seconds':86400,'warmup_start_ms':p.START,'warmup_end_exclusive_ms':p.END,'fixed_days':p.DAYS,'proposal_market_id':'SYNTHETIC','scope':'HISTORICAL_PREHEAT_ONLY_NOT_INDEPENDENT'}
rows=[]
for i in range(p.DAYS):
 a=p.START+i*p.DAY;c=100+i
 rows.append([a,str(c),str(c+2),str(c-2),str(c+1),'100',a+p.DAY-1,'10000',12,'20','2000','0'])
def go(x=None,err=None,binding=b):
 calls=[]
 def get(url):
  calls.append(url)
  if err:raise m.Stop(err)
  return json.dumps(rows if x is None else x).encode(),1000
 z=m.run(binding,get,False);return z,calls
z,c=go();assert z['status']=='PASS_LOCAL_DAILY_PREHEAT_STATE_ONLY' and z['warmup_bars']==60 and z['observed_count']==0 and len(c)==1;n=4
q=urllib.parse.parse_qs(urllib.parse.urlparse(c[0]).query);assert q=={'symbol':['SYNTESTUSDT'],'interval':['1d'],'startTime':[str(p.START)],'endTime':[str(p.END-1)],'timeZone':['0'],'limit':['60']};n+=1
for err in ('HTTP_403','HTTP_451','HTTP_429','TIMEOUT','RESPONSE_SIZE','PUBLIC_NETWORK_OR_TLS'):
 z,c=go(err=err);assert z['status']=='HOLD' and z['reason']==err and len(c)==1;n+=1
for case in ('gap','duplicate','current','truncated','bad_ohlc','bad_volume','malformed','wrong_time_unit','nonfinite'):
 x=copy.deepcopy(rows)
 if case=='gap':x[5][0]+=p.DAY
 if case=='duplicate':x[5]=x[4]
 if case=='current':x[-1][0]=p.END;x[-1][6]=p.END+p.DAY-1
 if case=='truncated':x=x[:-1]
 if case=='bad_ohlc':x[3][2]='0'
 if case=='bad_volume':x[3][9]='200'
 if case=='malformed':x[3]=x[3][:-1]
 if case=='wrong_time_unit':x[3][0]*=1000
 if case=='nonfinite':x[3][1]='NaN'
 z,c=go(x);assert z['status']=='HOLD' and not z['state_ready'] and len(c)==1;n+=1
for bad in ({**b,'base_asset':'BTC','symbol':'BTCUSDT'},{**b,'base_asset':'SOL','symbol':'SOLUSDT'},{**b,'product':'USDM_PERPETUAL'},{**b,'timeframe_seconds':60},{**b,'warmup_start_ms':p.START-p.DAY}):
 z,c=go(binding=bad);assert z['status']=='HOLD' and not c;n+=1
assert not Path('authorization.json').exists() and not Path('attempt-reservation.json').exists();n+=1
out={'status':'PASS_MOCK_DAILY_PREHEAT_ONLY','checks':n,'warmup_bars':60,'real_data_reads':0,'market_requests':0,'real_orders':0,'economic_scoring':False}
m.save('mock-technical.json',out);print(json.dumps(out))
