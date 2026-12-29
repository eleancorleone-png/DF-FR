import sys,json,stat,re,hashlib
from decimal import Decimal
from pathlib import Path
sys.dont_write_bytecode=True
from df_fr_runtime.contract import digest
R=Path(__file__).parent
n=0
def ck(x):
 global n
 if not x:raise AssertionError('LOCAL_TECHNICAL_CHECK')
 n+=1
def load(f):return json.loads((R/f).read_bytes())
def run():
 lock=load('lock.json');a=load('authorization.json');v=load('attempt-reservation.json');t=load('technical.json')
 ck(a=={'scope':'ONE_NARROW_SPOT_SNAPSHOT_ONLY',**{k:lock[k] for k in ('code_sha256','protocol_sha256','mock_sha256','prior_resource_sha256')}})
 ck(v['one_shot'] is True and v['scope']==a['scope'])
 ck(t['requests']==2 and t['selected']==1 and t['metadata_verified']==8 and t['metadata_rejected']==t['metadata_missing']==0)
 ck(all(t[k]==0 for k in ('market_values_output','price_values_output','source_time_values_output','data_hashes_output','new_ws_connections','real_orders')))
 ticks=load('ticker.private.json');short=load('shortlist.private.json');meta=load('metadata.private.json')['symbols'];p=load('proposals.private.json')
 seen=set();eligible=[];ex=dict(unmatched_suffix=0,frozen_or_existing=0,unusable_ticker=0,not_shortlisted=0)
 for x in ticks:
  s=x['symbol'];ck(s not in seen);seen.add(s)
  if not re.fullmatch(r'[A-Z0-9]{1,30}USDT',s):ex['unmatched_suffix']+=1;continue
  if s[:-4] in ('BTC','ETH','SOL'):ex['frozen_or_existing']+=1;continue
  try:
   z=Decimal(x['quoteVolume'])
   good=(type(x['openTime']) is type(x['closeTime']) is type(x['count']) is int and x['count']>0 and x['closeTime']-x['openTime'] in (86399999,86400000) and type(x['quoteVolume']) is str and 0<len(x['quoteVolume'])<=64 and z.is_finite() and z>0 and len(z.as_tuple().digits)<=64 and -64<=z.adjusted()<=64)
  except Exception:good=False
  if not good:ex['unusable_ticker']+=1;continue
  eligible.append((z,s))
 eligible.sort(key=lambda x:(x[0].copy_negate(),x[1]))
 ex['not_shortlisted']=len(eligible)-8
 ck(ex==t['preselection_exclusions'])
 names=[x[1] for x in eligible[:8]]
 ck(short['symbol_names']==names and len(set(names))==8 and short['scope']=='PROVISIONAL_NOT_MARKET_IDENTITY')
 ck(set(x['symbol'] for x in meta)==set(names) and len(meta)==8)
 values={s:z for z,s in eligible[:8]};ids={}
 for x in meta:
  s=x['symbol'];ck(x['baseAsset']+'USDT'==s and x['quoteAsset']=='USDT' and x['isSpotTradingAllowed'] is True and x['status']=='TRADING')
  fs={f['filterType']:f for f in x['filters']};ck(len(fs)==len(x['filters']))
  ck(Decimal(fs['PRICE_FILTER']['tickSize'])>0 and Decimal(fs['LOT_SIZE']['stepSize'])>0 and Decimal(fs['LOT_SIZE']['maxQty'])>=Decimal(fs['LOT_SIZE']['minQty']))
  ck(Decimal((fs.get('NOTIONAL') or fs['MIN_NOTIONAL'])['minNotional'])>=0)
  identity=dict(venue='BINANCE',product='SPOT',symbol=s,base_asset=x['baseAsset'],quote_asset='USDT',settle_asset='USDT',contract_family='NONE')
  mid=digest(identity);ids[mid]=s
 ck(len(p['rows'])==8 and p['budget']['used_streams']==p['budget']['used_cost_units']==1)
 high=[]
 for row in p['rows']:
  mid=row['market_id'];s=ids[mid];rank=sum(z>values[s] for z in values.values());tier='HIGH' if rank*3<8 else 'MID' if rank*3<16 else 'LOW'
  ck(row['identity']['symbol']==s and row['tiers']['quote_turnover']==tier and row['metric_status']['oi_notional']=='N_A')
  ck(row['metric_status']['market_cap']==row['metric_status']['spread_bp']=='UNKNOWN' and row['execution_authorized'] is False and row['formal_qualification']=='NOT_EVALUATED')
  if tier=='HIGH':high.append(mid)
 ck(p['selected_market_ids']==[min(high)])
 ck(len(next(r['compatible_material_ids'] for r in p['rows'] if r['market_id']==min(high)))==12)
 ck(p['actual_service_consumption']=='NOT_CONNECTED')
 ck(all(stat.S_IMODE((R/f).stat().st_mode)==0o600 for f in ['ticker.private.json','metadata.private.json','shortlist.private.json','proposals.private.json']))
 out=dict(status='PASS_NARROW_LOCAL_READONLY',checks=n,requests_receipt=2,shortlist=8,metadata_verified=8,selected=1,market_values_output=0,data_hashes_output=0,source_time_values_output=0,actual_service='NOT_CONNECTED',real_orders=0)
 (R/'independent-narrow-actual-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
 print(json.dumps(out,sort_keys=True))
try:run()
except Exception:print('LOCAL_INDEPENDENT_HOLD');sys.exit(1)
