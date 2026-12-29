"""Read-only local custody verification; no raw values or identity output."""
import os,json,stat,hashlib
from pathlib import Path
r=Path(__file__).resolve().parent
N=0
def ck(x):
 global N
 if not x:raise ValueError('LOCAL_CUSTODY_CHECK_FAILED')
 N+=1
def read(n):
 p=r/n;ck(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600)
 return json.loads(p.read_bytes())
def main():
 t=read('technical.json');a=read('authorization.json');l=read('lock.json');q=read('attempt-reservation.json')
 ck(a=={'scope':'ONE_BOUNDED_CM_METADATA_BBO_BATCH_ONLY',**l});ck(q=={'scope':a['scope'],'one_shot':True,'max_requests':3,'connections':0})
 ck(t['status']=='PASS_LOCAL_CM_METADATA_BBO_PROPOSALS_ONLY' and t['requests']==3 and t['selected']==2)
 ck(t['eligible_metadata_count']==sum(t['eligible_product_counts'].values()))
 raw=read('cm-metadata.private.json');bb=[read('bbo-1.private.json'),read('bbo-2.private.json')];p=read('proposals.private.json')
 plan=p['plan'];terms=p['terms'];ck(len(terms)==len(plan['selected_market_ids'])==2)
 ck({x['identity']['product'] for x in terms}=={'COINM_PERPETUAL','COINM_DELIVERY'})
 ck(len({x['identity']['base_asset'] for x in terms})==2)
 for c,b in zip(terms,bb):
  i=c['identity'];v=c['terms']
  ck(i['base_asset'] not in ('BTC','ETH','SOL') and i['quote_asset']=='USD' and i['settle_asset']==i['base_asset'] and i['contract_family']=='INVERSE')
  ms=[x for x in raw['symbols'] if x['symbol']==i['symbol']];ck(len(ms)==1)
  md=ms[0];ck(md['contractSize']==v['contract_size_quote'] and md['marginAsset']==i['settle_asset'] and md['contractStatus']=='TRADING')
  ck(v['delivery_ms'] is None if i['product']=='COINM_PERPETUAL' else v['delivery_ms']==md['deliveryDate'])
  if type(b)is list:ck(len(b)==1);b=b[0]
  ck(b['symbol']==i['symbol'] and b['pair']==v['pair'])
 for row in plan['rows']:
  ck(row['market_id'] in plan['selected_market_ids'] and row['execution_authorized'] is False and row['formal_qualification']=='NOT_EVALUATED' and row['compatible_material_ids']==[])
  ck(row['metric_status']=={'quote_turnover':'UNKNOWN','market_cap':'UNKNOWN','oi_notional':'UNKNOWN','spread_bp':'KNOWN'})
 ck(all(t[n]==0 for n in ('account_calls','data_hashes_output','market_values_output','new_ws_connections','real_orders','source_time_values_output')))
 ck(t['actual_source_service_consumption']=='NOT_CONNECTED')
 print(json.dumps({'status':'PASS_LOCAL_CM_PRIVATE_CUSTODY_CHECK_ONLY','checks':N,'requests_prior_batch':3,'selected_product_families':2,'selected_nonfrozen_distinct_bases':True,'private_raw_files':3,'market_requests_this_review':0,'market_values_output':0,'source_time_values_output':0,'data_hashes_output':0,'economic_values_output':0,'new_ws_connections':0,'account_calls':0,'real_orders':0},sort_keys=True))
if __name__=='__main__':
 try:main()
 except Exception:print(json.dumps({'status':'HOLD_LOCAL_CUSTODY','checks':N,'market_values_output':0}));raise SystemExit(1) from None

