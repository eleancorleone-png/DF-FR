"""Independent readback, no network. Only fixed technical counts and status leave host."""
import os,json,re,hashlib,stat
from decimal import Decimal,localcontext,Context
from pathlib import Path
R=Path(__file__).resolve().parent;O=Path('/home/northstarlab/df-fr-universe-public-snapshot-20261229-private')
N=0
def ck(b):
 global N
 if not b:raise ValueError('CHECK')
 N+=1
def load(p):
 def pairs(xs):
  d=dict(xs);ck(len(d)==len(xs));return d
 return json.loads(p.read_bytes(),object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError()))
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')).hexdigest()
def codehash(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def val(x):
 if not isinstance(x,str) or not 0<len(x)<=64:raise ValueError()
 d=Decimal(x)
 if not d.is_finite() or d<0 or len(d.as_tuple().digits)>64 or not -64<=d.adjusted()<=64:raise ValueError()
 return d
def main():
 os.umask(0o077)
 ck(stat.S_IMODE(R.stat().st_mode)==0o700)
 paths=['authorization.json','attempt-reservation.json','lock.json','protocol.json','technical.json','ticker.private.json','metadata.private.json','shortlist.private.json','proposals.private.json']
 ck(all((R/n).is_file() and not (R/n).is_symlink() and stat.S_IMODE((R/n).stat().st_mode)==0o600 for n in paths))
 l=load(R/'lock.json');auth=load(R/'authorization.json')
 pins={'code_sha256':R/'spot-narrow.py','protocol_sha256':R/'protocol.json','mock_sha256':R/'mock-technical.json','prior_resource_sha256':O/'resource-technical.json'}
 for k,p in pins.items():ck(codehash(p)==l[k])
 ck(auth=={'scope':'ONE_NARROW_SPOT_SNAPSHOT_ONLY',**{k:l[k] for k in pins}})
 ck(load(R/'attempt-reservation.json')=={'one_shot':True,'scope':auth['scope'],'connections_requested':0})
 proto=load(R/'protocol.json');ck(proto['ticker_url']=='https://data-api.binance.vision/api/v3/ticker/24hr?type=MINI&symbolStatus=TRADING' and proto['request_budget']==2 and proto['max_provisional_shortlist']==8)
 ck(load(O/'technical.json')['products']['SPOT']=={'status':'HOLD','reason':'RESPONSE_SIZE','requests':1})
 ticks=load(R/'ticker.private.json');ck(type(ticks)is list)
 mini={'symbol','openPrice','highPrice','lowPrice','lastPrice','volume','quoteVolume','openTime','closeTime','firstId','lastId','count'}
 ck(all(type(x)is dict and set(x)==mini for x in ticks))
 ck(len({t['symbol'] for t in ticks})==len(ticks))
 pattern=re.compile(r'[A-Z0-9]{1,30}USDT\Z');frozen={'BTC','ETH','SOL'}
 excluded=dict(unmatched_suffix=0,frozen_or_existing=0,unusable_ticker=0,not_shortlisted=0)
 eligible=[]
 for t in ticks:
  s=t['symbol']
  if not pattern.fullmatch(s):excluded['unmatched_suffix']+=1;continue
  if s[:-4] in frozen:excluded['frozen_or_existing']+=1;continue
  if type(t['openTime'])is not int or type(t['closeTime'])is not int or t['closeTime']-t['openTime'] not in (86399999,86400000) or type(t['count'])is not int or t['count']<=0:
   excluded['unusable_ticker']+=1;continue
  try:v=val(t['quoteVolume'])
  except ValueError:excluded['unusable_ticker']+=1;continue
  if not v:excluded['unusable_ticker']+=1;continue
  eligible.append((v,s))
 with localcontext(Context(prec=64)):
  eligible.sort(key=lambda z:(z[0].copy_negate(),z[1]))
 shortlist=[s for _,s in eligible[:8]];excluded['not_shortlisted']=len(eligible)-len(shortlist)
 short=load(R/'shortlist.private.json');ck(short['symbol_names']==shortlist and len(shortlist)==8 and short['scope']=='PROVISIONAL_NOT_MARKET_IDENTITY' and type(short['source_receipt_mono_ns'])is int)
 meta=load(R/'metadata.private.json')['symbols'];ck(len(meta)==len({z['symbol'] for z in meta})==8 and {z['symbol'] for z in meta}==set(shortlist))
 for z in meta:
  ck(z['baseAsset']+z['quoteAsset']==z['symbol'] and z['baseAsset'] not in frozen and z['quoteAsset']=='USDT' and z['isSpotTradingAllowed'] is True and z['status']=='TRADING')
  fs={f['filterType']:f for f in z['filters']};ck(len(fs)==len(z['filters']))
  p,b,c=fs['PRICE_FILTER'],fs['LOT_SIZE'],fs.get('NOTIONAL',fs.get('MIN_NOTIONAL'))
  ck(val(p['tickSize'])>0 and val(b['stepSize'])>0 and val(b['maxQty'])>=val(b['minQty']) and val(c['minNotional'])>=0)
 proposal=load(R/'proposals.private.json');rows=proposal['rows'];ck(len(rows)==8 and len(proposal['selected_market_ids'])==1)
 values={s:v for v,s in eligible[:8]};ids={}
 for row in rows:
  x=row['identity'];name=x['symbol']
  ck(name in shortlist and x=={'venue':'BINANCE','product':'SPOT','symbol':name,'base_asset':name[:-4],'quote_asset':'USDT','settle_asset':'USDT','contract_family':'NONE','source_id':'BINANCE.SPOT.PUBLIC','asset_key':None})
  mid=digest({k:x[k] for k in x if k not in ('asset_key','source_id')});ck(row['market_id']==mid);ids[mid]=name
  rank=sum(v>values[name] for v in values.values());tier='HIGH' if rank*3<8 else 'MID' if rank*3<16 else 'LOW'
  ck(row['tiers']=={'quote_turnover':tier,'market_cap':'UNKNOWN','oi_notional':'N_A','spread_bp':'UNKNOWN'})
  ck(row['metric_status']=={'quote_turnover':'KNOWN','market_cap':'UNKNOWN','oi_notional':'N_A','spread_bp':'UNKNOWN'})
  ck(row['cost_units']==1 and row['execution_authorized'] is False and row['formal_qualification']=='NOT_EVALUATED')
 ck(len(ids)==8 and set(ids.values())==set(shortlist))
 high=sorted(row['market_id'] for row in rows if row['tiers']['quote_turnover']=='HIGH')
 selected=proposal['selected_market_ids'][0]
 ck(selected==high[0])
 seed=Path('/home/northstarlab/df-fr-wide-shadow-seeds-20261229-private/candidate-seeds.json')
 daily=Path('/home/northstarlab/df-fr-daily-prototype-material-20261229-private/prototype-material.json')
 ck(codehash(seed)=='029cc1099e93a69741486885f02f0e3258c87ff64c81d7ec5548dd793634c902' and codehash(daily)=='e66128917b85f329b3cfd05154ea09cc7a4c52aac31269af7a7bc5fb03e4e44e')
 compat=sorted(x['native_candidate_id'] for x in load(seed)['rows']);ck(len(compat)==len(set(compat))==12 and len(load(daily)['entries'])==6)
 for row in rows:
  yes=row['market_id']==selected
  ck(row['disposition']==('RESEARCH_OBSERVATION_PROPOSAL_ONLY' if yes else 'DEFER_CAPACITY'))
  ck(row['compatible_material_ids']==(compat if yes else []))
 ck(proposal['budget']=={'used_streams':1,'used_cost_units':1,'unused_cost_units':0,'max_streams':1,'max_cost_units':1})
 ck(proposal['actual_service_consumption']=='NOT_CONNECTED' and proposal['real_orders']==0)
 r=load(R/'technical.json');ck(r['status']=='PASS_LOCAL_SHORTLIST_RESEARCH_PROPOSAL_ONLY' and r['requests']==2 and r['shortlisted']==8 and r['metadata_verified']==8 and r['selected']==1 and r['metadata_missing']==0 and r['metadata_rejected']==0 and r['preselection_exclusions']==excluded)
 ck(all(r[k]==0 for k in ('market_values_output','price_values_output','source_time_values_output','data_hashes_output','new_ws_connections','real_orders')))
 out={'status':'PASS_INDEPENDENT_NARROW_SPOT_READBACK_ONLY','checks':N,'shortlist_verified':8,'selected_proposals':1,'compatible_one_minute_materials':12,'daily_materials_not_consumed':6,'scope':'SINGLE_FIXED_SPOT_SHORTLIST_ONLY','request_count_reported':2,'actual_source_times_recomputed':False,'monotonic_age_independently_recomputed':False,'new_market_requests':0,'new_ws_connections':0,'market_values_output':0,'symbol_rank_values_output':0,'source_times_output':0,'data_hashes_output':0,'real_orders':0,'formal_qualification':'NOT_EVALUATED','actual_service_consumption':'NOT_CONNECTED'}
 with (R/'independent-actual-narrow-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':
 try:main()
 except Exception:print(json.dumps({'status':'HOLD_INDEPENDENT_READBACK','passed_checks':N,'new_market_requests':0,'market_values_output':0}));raise SystemExit(1) from None
