"""Local metadata-only suitability check: never returns data, dates, prices or raw hashes."""
import json,hashlib,stat,datetime
from pathlib import Path
ROOT=Path('/home/northstarlab')
P=ROOT/'df-fr-binance-seven-spot-resume-r1-20261228-private/capture'
C=ROOT/'df-fr-fkd-supertrend-daily-20261229-private/private-local-contract.json'
def h(raw):return hashlib.sha256(raw).hexdigest()
def private(p):assert p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600;return p.read_bytes()
try:
 c=json.loads(private(C));praw=private(P/'panel.private.json');mraw=private(P/'manifest.private.json')
 assert c['schema']=='DF-FR.BINANCE.VISION.SEVEN_SPOT.DAILY.2019_2024.v1' and c['history']=='EXPOSED_HISTORICAL_REVIEWED' and c['processing']=='ORIGINAL_HOST_LOCAL_ONLY_APPROVED' and c['output']=='PRIVATE_AGGREGATES_NO_TRANSFER'
 assert h(praw)==c['panel_sha256'] and h(mraw)==c['manifest_sha256']
 panel=json.loads(praw);assert panel['schema']==c['schema'] and panel['manifest_sha256']==c['manifest_sha256']
 ds=panel['daily'];assert len(ds)==7
 ready=0
 for asset,m in ds.items():
  # Identity and continuity only; no numeric values read or returned.
  labels=sorted(m)
  assert labels and all(type(m[x]) is list and len(m[x])==8 and type(m[x][0]) is str for x in labels)
  # Same-symbol contiguous trailing history; never cross a ticker change/gap.
  count=1
  for k in range(len(labels)-1,0,-1):
   a,b=labels[k-1],labels[k]
   if m[a][0]!=m[b][0] or datetime.date.fromisoformat(b)-datetime.date.fromisoformat(a)!=datetime.timedelta(days=1):break
   count+=1
  if count>=23:ready+=1
 sol=any('SOL'==asset or any(r[0]=='SOL' for r in m.values()) for asset,m in ds.items())
 out={'status':'PASS_LOCAL_EXPOSED_DAILY_METADATA_ONLY','source_identity_verified':True,'local_contract_verified':True,'daily_asset_count':len(ds),'trailing_same_symbol_23bar_warmup_capable_count':ready,'matching_current_sol_symbol':sol,'current_active_sol_daily_warmup':'HOLD' if not sol else 'REQUIRES_PROSPECTIVE_CLOCK_CHECK','historical_only':True,'independent_financial_evidence':'NOT_ESTABLISHED','numeric_market_values_output':0,'market_time_values_output':0,'data_hashes_output':0,'market_requests':0,'real_orders':0}
except Exception:
 out={'status':'HOLD_LOCAL_METADATA','numeric_market_values_output':0,'market_time_values_output':0,'data_hashes_output':0,'market_requests':0,'real_orders':0}
with Path('local-source-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out))
