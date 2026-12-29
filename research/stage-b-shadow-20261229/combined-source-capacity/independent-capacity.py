import sys,json,stat,time,re,hashlib
from pathlib import Path
R=Path(__file__).parent;H=R.parent;n=0
def ck(x):
 global n
 if not x:raise AssertionError('LOCAL_CONTRACT')
 n+=1
def load(p):
 ck(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600)
 return json.loads(p.read_bytes())
def main():
 p=load(R/'technical-proposals.private.json');t=load(R/'metadata-proposals-technical.json')
 files=[H/'df-fr-shared-arrival-journal-20261229-private/spot-parameterized-r1/lane-01/binding.private.json',H/'df-fr-usdm-parameterized-source-20261229-private/lane-002/config.private.json',H/'df-fr-coinm-source-20261229-private/perp/binding.private.json',H/'df-fr-coinm-source-20261229-private/dated/binding.private.json']
 exclusion={'BTC','ETH','SOL'}|{load(f)['identity']['base_asset'] for f in files}
 ck(len(exclusion)==t['excluded_frozen_active_hold_base_count']==7)
 domains=['COINM_DELIVERY','SPOT','COINM_PERPETUAL','USDM_DELIVERY','USDM_PERPETUAL'];g={x:[] for x in domains}
 s=load(H/'df-fr-universe-spot-narrow-20261229-private/metadata.private.json')['symbols']
 u=load(H/'df-fr-universe-public-snapshot-20261229-private/USDM_PERPETUAL-metadata.private.json')['symbols']
 c=load(H/'df-fr-coinm-directory-20261229-private/cm-metadata.private.json')['symbols']
 now=time.time_ns()//1000000
 def valid(b):return type(b)is str and re.fullmatch(r'[A-Z0-9]{1,30}',b) is not None and b not in exclusion
 for kind,xs in [('S',s),('U',u),('C',c)]:
  for z in xs:
   b=z.get('baseAsset');sym=z.get('symbol');tpe=z.get('contractType')
   if not valid(b):continue
   if kind=='S':
    if z['quoteAsset']=='USDT' and sym==b+'USDT' and z['status']=='TRADING' and z.get('isSpotTradingAllowed') is True:g['SPOT'].append((sym,b))
   if kind=='U' and z.get('quoteAsset')==z.get('marginAsset')=='USDT' and z.get('underlyingType')=='COIN' and z.get('status')=='TRADING':
    if tpe=='PERPETUAL' and sym==b+'USDT':g['USDM_PERPETUAL'].append((sym,b))
    if tpe in ('CURRENT_QUARTER','NEXT_QUARTER') and type(z.get('deliveryDate'))is int and z['deliveryDate']>now+86400000 and re.fullmatch(re.escape(b)+r'USDT_[0-9]{6}',sym):g['USDM_DELIVERY'].append((sym,b))
   if kind=='C' and z.get('quoteAsset')=='USD' and z.get('marginAsset')==b and z.get('pair')==b+'USD' and z.get('contractStatus')=='TRADING' and z.get('underlyingType')=='COIN' and type(z.get('contractSize'))is int and z['contractSize']>0:
    if tpe=='PERPETUAL' and sym==b+'USD_PERP':g['COINM_PERPETUAL'].append((sym,b))
    if tpe in ('CURRENT_QUARTER','NEXT_QUARTER') and type(z.get('deliveryDate'))is int and z['deliveryDate']>now+86400000 and re.fullmatch(re.escape(b)+r'USD_[0-9]{6}',sym):g['COINM_DELIVERY'].append((sym,b))
 ck({k:len(v) for k,v in g.items()}==t['available_metadata_after_active_and_hold_exclusion'])
 seen=set(exclusion)
 for k in domains:
  expect=[]
  for sym,b in sorted(g[k]):
   if b in seen:continue
   expect.append((sym,b));seen.add(b)
   if len(expect)==2:break
  rows=p['proposals'][k]
  ck(expect==[(x['identity']['symbol'],x['identity']['base_asset']) for x in rows])
  for x in rows:
   ck(x['identity']['product']==k and x['status']=='METADATA_ONLY_NOT_CURRENTLY_PROVEN' and x['source_service']=='NOT_CONNECTED' and x['execution_authorized'] is False and x['formal_qualification']=='NOT_EVALUATED')
   ck(all(v=='UNKNOWN' or (f=='oi_notional' and k=='SPOT' and v=='N_A') for f,v in x['metric_status'].items()))
 ck(len(seen)-len(exclusion)==7 and p['snapshot_current_status']=='UNKNOWN' and p['not_a_quality_ranking'] is True)
 ck(all(t[x]==0 for x in ('market_requests','source_connections','market_values_output','data_hashes_output','economic_values_output','real_orders')))
 out=dict(status='PASS_METADATA_DEFERRED_READONLY_ONLY',checks=n,distinct_proposals=7,source_status='UNKNOWN',actual_connections=0,market_requests=0,market_values_output=0,data_hashes_output=0,economic_values_output=0)
 (R/'independent-capacity-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n');print(json.dumps(out,sort_keys=True))
try:main()
except Exception:print('LOCAL_INDEPENDENT_HOLD');sys.exit(1)
