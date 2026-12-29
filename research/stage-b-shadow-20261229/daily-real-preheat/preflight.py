"""Local read-only proposal/old-history metadata check. No network or data output."""
import json,hashlib,stat,datetime
from pathlib import Path
ROOT=Path('/home/northstarlab')
R=Path(__file__).resolve().parent
N=ROOT/'df-fr-universe-spot-narrow-20261229-private'
OLD=ROOT/'df-fr-binance-seven-spot-resume-r1-20261228-private/capture'
C=ROOT/'df-fr-fkd-supertrend-daily-20261229-private/private-local-contract.json'
DAY=86400000;DAYS=60
END=int(datetime.datetime(2026,12,29,tzinfo=datetime.timezone.utc).timestamp())*1000;START=END-DAYS*DAY
def h(x):return hashlib.sha256(x).hexdigest()
def private(p):assert p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600;return p.read_bytes()
def save(name,obj):
 with (R/name).open('x') as f:json.dump(obj,f,sort_keys=True);f.write('\n')
 assert stat.S_IMODE((R/name).stat().st_mode)==0o600
def bind():
 t=json.loads(private(N/'technical.json'));assert t['status']=='PASS_LOCAL_SHORTLIST_RESEARCH_PROPOSAL_ONLY' and t['selected']==1 and t['metadata_verified']==8 and t['real_orders']==0
 p=json.loads(private(N/'proposals.private.json'));assert p['schema']=='df-fr/research-universe-proposals/v1' and len(p['selected_market_ids'])==1
 r=[x for x in p['rows'] if x['market_id']==p['selected_market_ids'][0]];assert len(r)==1
 q=r[0];i=q['identity'];assert q['disposition']=='RESEARCH_OBSERVATION_PROPOSAL_ONLY' and i['product']=='SPOT' and i['venue']=='BINANCE' and i['source_id']=='BINANCE.SPOT.PUBLIC' and i['quote_asset']==i['settle_asset']=='USDT' and i['contract_family']=='NONE' and i['symbol']==i['base_asset']+'USDT' and i['base_asset'] not in ('SOL','BTC','ETH') and len(q['compatible_material_ids'])==12
 # Independent final metadata identity from already captured response; no ticker/metric values consumed.
 md=json.loads(private(N/'metadata.private.json'));rr=[z for z in md['symbols'] if z['symbol']==i['symbol']]
 assert len(rr)==1 and rr[0]['baseAsset']==i['base_asset'] and rr[0]['quoteAsset']=='USDT' and rr[0]['status']=='TRADING' and rr[0]['isSpotTradingAllowed'] is True
 return {'source_id':i['source_id'],'symbol':i['symbol'],'base_asset':i['base_asset'],'product':'SPOT','quote_asset':'USDT','timeframe_seconds':86400,'warmup_start_ms':START,'warmup_end_exclusive_ms':END,'fixed_days':DAYS,'proposal_market_id':q['market_id'],'scope':'HISTORICAL_PREHEAT_ONLY_NOT_INDEPENDENT'}
def local_coverage(binding):
 c=json.loads(private(C));r=private(OLD/'panel.private.json');mm=private(OLD/'manifest.private.json')
 assert c['history']=='EXPOSED_HISTORICAL_REVIEWED' and c['processing']=='ORIGINAL_HOST_LOCAL_ONLY_APPROVED' and c['output']=='PRIVATE_AGGREGATES_NO_TRANSFER' and h(r)==c['panel_sha256'] and h(mm)==c['manifest_sha256']
 p=json.loads(r);assert p['schema']==c['schema'] and p['manifest_sha256']==c['manifest_sha256']
 dates=[datetime.datetime.fromtimestamp((START+i*DAY)//1000,datetime.timezone.utc).date().isoformat() for i in range(DAYS)]
 matching=[]
 for asset,z in p['daily'].items():
  if not any(type(v)is list and v and v[0]==binding['base_asset'] for v in z.values()):continue
  matching.append(z)
 coverage=any(all(k in z and z[k][0]==binding['base_asset'] for k in dates) for z in matching)
 return bool(matching),coverage
if __name__=='__main__':
 import os
 os.umask(0o077)
 try:
  b=bind();matched,covered=local_coverage(b)
  save('binding.private.json',b)
  out={'status':'PASS_LOCAL_NEW_SPOT_BINDING_METADATA_ONLY','proposal_verified':True,'same_symbol_existing_history':matched,'fixed_window_60day_coverage':covered,'new_get_required_for_preheat':not covered,'historical_only':True,'market_values_output':0,'market_time_values_output':0,'data_hashes_output':0,'market_requests':0,'real_orders':0}
 except Exception:out={'status':'HOLD_LOCAL_BINDING_OR_METADATA','market_values_output':0,'market_time_values_output':0,'data_hashes_output':0,'market_requests':0,'real_orders':0}
 save('preflight-technical.json',out);print(json.dumps(out))
