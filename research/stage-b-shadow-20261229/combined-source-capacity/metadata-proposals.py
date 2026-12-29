"""Metadata-only exploratory batch proposal; no rankings, GET or source activation."""
import os,sys,json,hashlib,stat,time,re
from pathlib import Path
R=Path(__file__).resolve().parent;H=R.parent
sys.dont_write_bytecode=True
OLD=H/'df-fr-universe-public-snapshot-20261229-private'
assert hashlib.sha256((OLD/'universe.py').read_bytes()).hexdigest()=='ee854e9280bbc44a04b43b40db1c7090e68e1c9b3963e5f3f4378ae0f33c5424'
sys.path.insert(0,str(OLD))
import universe as U
def read(p):
 assert p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600
 return json.loads(p.read_bytes())
def ident(prod,base,sym,quote,settle,kind,source):
 x={'venue':'BINANCE','product':prod,'symbol':sym,'base_asset':base,'quote_asset':quote,'settle_asset':settle,'contract_family':kind,'source_id':source,'asset_key':None}
 U.identity(x);return x
def main():
 os.umask(0o077)
 # Current and TLS HOLD source identities read only locally; no market payload.
 bindings=[H/'df-fr-shared-arrival-journal-20261229-private/spot-parameterized-r1/lane-01/binding.private.json',H/'df-fr-usdm-parameterized-source-20261229-private/lane-002/config.private.json',H/'df-fr-coinm-source-20261229-private/perp/binding.private.json',H/'df-fr-coinm-source-20261229-private/dated/binding.private.json']
 bases={'BTC','ETH','SOL'}|{read(p)['identity']['base_asset'] for p in bindings}
 universe={k:[] for k in ('SPOT','USDM_PERPETUAL','USDM_DELIVERY','COINM_PERPETUAL','COINM_DELIVERY')}
 def add(x,terms=None):universe[x['product']].append({'identity':x,'terms':terms,'status':'METADATA_ONLY_NOT_CURRENTLY_PROVEN','source_service':'NOT_CONNECTED','metric_status':{k:'UNKNOWN' if k!='oi_notional' or x['product']!='SPOT' else 'N_A' for k in U.FIELDS},'execution_authorized':False,'formal_qualification':'NOT_EVALUATED'})
 def baseok(x):return type(x)is str and re.fullmatch('[A-Z0-9]{1,30}',x) is not None and x not in bases
 s=read(H/'df-fr-universe-spot-narrow-20261229-private/metadata.private.json')
 for z in s['symbols']:
  b=z.get('baseAsset');sym=z.get('symbol')
  if baseok(b) and sym==b+'USDT' and z.get('quoteAsset')=='USDT' and z.get('status')=='TRADING' and z.get('isSpotTradingAllowed') is True:add(ident('SPOT',b,sym,'USDT','USDT','NONE','BINANCE.SPOT.PUBLIC'))
 um=read(OLD/'USDM_PERPETUAL-metadata.private.json')
 now=time.time_ns()//1000000
 for z in um['symbols']:
  b=z.get('baseAsset');sym=z.get('symbol');typ=z.get('contractType')
  if not (baseok(b) and z.get('quoteAsset')==z.get('marginAsset')=='USDT' and z.get('underlyingType')=='COIN' and z.get('status')=='TRADING'):continue
  if typ=='PERPETUAL' and sym==b+'USDT':add(ident('USDM_PERPETUAL',b,sym,'USDT','USDT','LINEAR','BINANCE.USDM.PUBLIC'))
  elif typ in ('CURRENT_QUARTER','NEXT_QUARTER') and type(z.get('deliveryDate'))is int and z['deliveryDate']>now+86400000 and re.fullmatch(re.escape(b)+r'USDT_[0-9]{6}',sym):add(ident('USDM_DELIVERY',b,sym,'USDT','USDT','LINEAR','BINANCE.USDM.PUBLIC'),{'delivery_ms':z['deliveryDate'],'contract_type':typ})
 cm=read(H/'df-fr-coinm-directory-20261229-private/cm-metadata.private.json')
 for z in cm['symbols']:
  b=z.get('baseAsset');sym=z.get('symbol');typ=z.get('contractType')
  if not(baseok(b) and z.get('quoteAsset')=='USD' and z.get('marginAsset')==b and z.get('pair')==b+'USD' and z.get('contractStatus')=='TRADING' and z.get('underlyingType')=='COIN' and type(z.get('contractSize'))is int and z['contractSize']>0):continue
  terms={'contract_size_quote':z['contractSize'],'contract_type':typ,'delivery_ms':None}
  if typ=='PERPETUAL' and sym==b+'USD_PERP':add(ident('COINM_PERPETUAL',b,sym,'USD',b,'INVERSE','BINANCE.COINM.PUBLIC'),terms)
  elif typ in ('CURRENT_QUARTER','NEXT_QUARTER') and type(z.get('deliveryDate'))is int and z['deliveryDate']>now+86400000 and re.fullmatch(re.escape(b)+r'USD_[0-9]{6}',sym):
   terms['delivery_ms']=z['deliveryDate'];add(ident('COINM_DELIVERY',b,sym,'USD',b,'INVERSE','BINANCE.COINM.PUBLIC'),terms)
 for group in universe.values():
  sy=[x['identity']['symbol'] for x in group];assert len(sy)==len(set(sy))
 # Limited exploratory proposal; prioritize smaller domain before broad U to
 # retain cross-domain distinct base. No inference of liquidity/alpha.
 used=set(bases);proposals={}
 for k in ('COINM_DELIVERY','SPOT','COINM_PERPETUAL','USDM_DELIVERY','USDM_PERPETUAL'):
  chosen=[]
  for x in sorted(universe[k],key=lambda x:x['identity']['symbol']):
   b=x['identity']['base_asset']
   if b in used:continue
   chosen.append(x);used.add(b)
   if len(chosen)==2:break
  proposals[k]=chosen
 # No source auth or live URL exposed; future per-domain cold binding required.
 with (R/'technical-proposals.private.json').open('x')as f:json.dump({'schema':'METADATA_ONLY_DEFERRED_TECHNICAL_PROPOSALS','proposals':proposals,'snapshot_current_status':'UNKNOWN','not_a_quality_ranking':True},f,sort_keys=True);f.write('\n')
 assert stat.S_IMODE((R/'technical-proposals.private.json').stat().st_mode)==0o600
 print(json.dumps({'status':'PASS_LOCAL_METADATA_ONLY_DEFERRED_PROPOSALS','available_metadata_after_active_and_hold_exclusion':{k:len(v)for k,v in universe.items()},'technical_proposal_counts':{k:len(v)for k,v in proposals.items()},'excluded_frozen_active_hold_base_count':len(bases),'distinct_base_proposals':len(used)-len(bases),'current_status_freshness':'UNKNOWN','quality_ranking':'NOT_EVALUATED','market_requests':0,'source_connections':0,'market_values_output':0,'data_hashes_output':0,'economic_values_output':0,'real_orders':0},sort_keys=True))
if __name__=='__main__':
 try:main()
 except Exception:print(json.dumps({'status':'HOLD_METADATA_ONLY_LOCAL_CONTRACT','market_values_output':0,'real_orders':0}));raise SystemExit(1) from None

