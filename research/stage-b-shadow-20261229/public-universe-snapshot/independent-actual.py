import sys,json,hashlib,stat
from decimal import Decimal
from pathlib import Path
sys.dont_write_bytecode=True
import snapshot as m
from df_fr_runtime.contract import digest
R=Path(__file__).parent
n=0
def ck(b):
 global n
 if not b:raise AssertionError('LOCAL_TECHNICAL_CHECK')
 n+=1
def load(name):return json.loads((R/name).read_bytes())
def run():
 l=m.shared_lock();a=load('authorization.json');v=load('attempt-reservation.json');t=load('technical.json')
 ck(a==dict(scope='ONE_BATCH_PUBLIC_METADATA_ONLY',code_sha256=l['code_sha256'],protocol_sha256=l['protocol_sha256'],resource_sha256=l['resource_sha256'],mock_sha256=l['mock_sha256']))
 ck(v['scope']==a['scope'] and v['one_shot'] is True)
 ck(t['products']['SPOT']==dict(reason='RESPONSE_SIZE',requests=1,status='HOLD'))
 ck(not list(R.glob('SPOT-*.private.json')))
 ck(t['products']['USDM_PERPETUAL']['requests']==2)
 ck(t['data_hashes_output']==t['market_values_output']==t['price_values_output']==t['source_time_values_output']==t['new_ws_connections']==t['real_orders']==0)
 ck(t['actual_source_service_consumption']=='NOT_CONNECTED' and t['formal_qualification']=='NOT_EVALUATED')
 info=load('USDM_PERPETUAL-metadata.private.json')['symbols'];ticks=load('USDM_PERPETUAL-ticker.private.json')
 ck(len({x['symbol'] for x in info})==len(info) and len({x['symbol'] for x in ticks})==len(ticks))
 eligible={x['symbol']:x for x in info if x['quoteAsset']=='USDT' and x.get('contractType')=='PERPETUAL' and x.get('marginAsset')=='USDT' and x.get('underlyingType')=='COIN' and x['symbol']!='SOLUSDT'}
 ck(len(eligible)==655 and sum(x['symbol']=='SOLUSDT' and x['quoteAsset']=='USDT' and x.get('contractType')=='PERPETUAL' and x.get('marginAsset')=='USDT' and x.get('underlyingType')=='COIN' for x in info)==1 and len(info)-len(eligible)-1==327)
 private=load('proposals.private.json');ck(set(private)=={'USDM_PERPETUAL'})
 p=private['USDM_PERPETUAL'];rows=p['rows'];ck(len(rows)==655 and len({x['identity']['symbol'] for x in rows})==655)
 ck(p['budget']['used_streams']==p['budget']['used_cost_units']==p['budget']['max_streams']==p['budget']['max_cost_units']==1)
 ck(len(p['selected_market_ids'])==1 and p['actual_service_consumption']=='NOT_CONNECTED')
 by={x['symbol']:x for x in ticks};known={};ids={}
 for x in rows:
  q=x['identity'];s=q['symbol'];e=eligible[s]
  ck(q==dict(venue='BINANCE',product='USDM_PERPETUAL',symbol=s,base_asset=e['baseAsset'],quote_asset='USDT',settle_asset='USDT',contract_family='LINEAR',source_id='BINANCE.USDM.PUBLIC',asset_key=None))
  id=digest({k:q[k] for k in sorted(q.keys()-{'source_id','asset_key'})});ck(id==x['market_id']);ids[id]=x
  ck(x['execution_authorized'] is False and x['formal_qualification']=='NOT_EVALUATED' and x['compatible_material_ids']==[])
  ck(all(x['metric_status'][k]=='UNKNOWN' for k in ('market_cap','spread_bp','oi_notional')))
  if q['base_asset'] in ('BTC','ETH'):ck(x['disposition']=='EXCLUDED_FROZEN_RESEARCH_SCOPE');continue
  if e['status']!='TRADING':ck(x['disposition']=='HOLD_MARKET_STATUS');continue
  b=by.get(s)
  if not b or type(b.get('quoteVolume')) is not str or type(b.get('openTime')) is not int or type(b.get('closeTime')) is not int or b['closeTime']<=b['openTime']:ck(x['metric_status']['quote_turnover']=='UNKNOWN');continue
  try:
   val=Decimal(b['quoteVolume'])
   valid=0<len(b['quoteVolume'])<=64 and val.is_finite() and val>=0 and len(val.as_tuple().digits)<=64 and -64<=val.adjusted()<=64
  except Exception:valid=False
  if valid:known[id]=val;ck(x['metric_status']['quote_turnover']=='KNOWN')
  else:ck(x['metric_status']['quote_turnover']=='INVALID_NUMERIC')
 high=[]
 for id,val in known.items():
  rank=sum(v>val for v in known.values())
  tier='HIGH' if rank*3<len(known) else 'MID' if rank*3<2*len(known) else 'LOW'
  ck(ids[id]['tiers']['quote_turnover']==tier)
  if tier=='HIGH':high.append(id)
 ck(p['selected_market_ids']==[min(high)])
 ck(ids[min(high)]['disposition']=='RESEARCH_OBSERVATION_PROPOSAL_ONLY')
 ck(all(stat.S_IMODE((R/f).stat().st_mode)==0o600 for f in ('USDM_PERPETUAL-metadata.private.json','USDM_PERPETUAL-ticker.private.json','proposals.private.json')))
 out=dict(status='PASS_LOCAL_READONLY_PROPOSAL_SCOPE',checks=n,spot='HOLD_RESPONSE_SIZE_RECEIPT_ONLY',usdm_rows=len(rows),selected=1,actual_gets_receipt=3,ws_connections=0,real_orders=0,market_values_output=0,data_hashes_output=0,source_time_values_output=0,actual_service='NOT_CONNECTED')
 (R/'independent-actual-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
 print(json.dumps(out,sort_keys=True))
try:run()
except Exception:
 print('LOCAL_INDEPENDENT_HOLD');sys.exit(1)
