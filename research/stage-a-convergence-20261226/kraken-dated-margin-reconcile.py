"""Compare dated product announcement, current official table and retained public API snapshot."""
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D
import hashlib,json,datetime as dt
P=Path(__file__).resolve().parent
raw=(P/'kraken-instrument-scope-private.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()=="038ce8bd44b0dae04b54be5965814f3e294b72833a6a94d1c8e2a9dbe838076b"
j=json.loads(raw,parse_float=D)
# Factual threshold/rate tuples from the cited official public current margin table.
thresholds={'PF_XBTUSD':[0,1000000,3000000,5000000,10000000,30000000,50000000,150000000],'PF_ETHUSD':[0,500000,2000000,5000000,10000000,30000000,50000000,150000000]}
im=list(map(F,['.01','.02','.04','.05','.10','.20','.30','.50']))
mm=list(map(F,['.005','.01','.02','.025','.05','.10','.15','.25']))
def tranche(n,ts,rs):
 return sum((max(F(0),min(n,b)-a)*r for a,b,r in zip(ts,ts[1:]+[n],rs)),F(0))
def independent(n,ts,rs):
 # Integral of a step function: base + marginal increments.
 return n*rs[0]+sum((max(F(0),n-t)*(r-prev) for t,r,prev in zip(ts[1:],rs[1:],rs)),F(0))
checks=0;math_checks=0;cliff_differences=0;controls=[]
for x in j['instruments']:
 a=x['symbol'];ts=thresholds[a]
 for field in ('marginLevels','retailMarginLevels'):
  levels=x[field];assert len(levels)==8
  for k,z in enumerate(levels):
   assert F(z['numNonContractUnits'])==ts[k]
   assert F(z['initialMargin'])==im[k] and F(z['maintenanceMargin'])==mm[k];checks+=3
 # Relevant four nominal buckets plus immediate tier boundaries; no real leverage or orders.
 amounts=set([0,1000,10000,100000,1000000])
 for t in ts:
  amounts.update([t,t+1])
  if t:amounts.add(t-1)
 for n in sorted(amounts):
  for typ,rs in [('IM',im),('MM',mm)]:
   v=tranche(F(n),ts,rs);o=independent(F(n),ts,rs);assert v==o and 0<=v<=n;math_checks+=2
   cliff=n*rs[max(i for i,t in enumerate(ts) if t<=n)]
   assert cliff>=v;cliff_differences+=cliff!=v;math_checks+=1
   if n in (1000,10000,100000,1000000) and typ=='IM':
    controls.append({'asset':a,'notional_usd':n,'initial_margin_tranche_model_exact_usd':str(v),'blind_cliff_diff':str(cliff-v)})
# Announcement describes progressive max leverage/IM; MM extension is only inference.
r={'status':'SCOPED_DATED_2026_05_15_CURRENT_MARGIN_RECONCILIATION','announcement_date':'2026-05-15','announcement_url':'https://blog.kraken.com/product/margin/100x-leverage-on-btc-and-eth-perps','announced_change':'Maximum eligible leverage changed from 50 to 100 on specified two contracts; published tranche schedule, no exact intra-day activation or old full tier table. No assumption user eligible, no actual leverage.','public_current_table_url':'https://support.kraken.com/articles/360022632452-derivatives-margin-schedule-maximum-leverage','actual_api_server_time':j['serverTime'],'current_api_docs':'https://docs.kraken.com/api-reference/instrument-details/get-instruments','current_api_filtered_sha256':hashlib.sha256(raw).hexdigest(),'current_public_table_three_field_matches':checks,'exact_piecewise_and_cliff_controls':math_checks,'cliff_mismatch_controls':cliff_differences,'current_four_nominal_controls':controls,'date_evidence_limitation':'Announcement shows new IM ceiling by the dated article; exact activation timestamp, historical MM schedule, changes after announcement and jurisdiction/account applicability not established. MM tranche math is a declared candidate interpretation, not exchange proof. Prior API example from 2022 not evidence of full pre-change schedule.','raw_rows_public':0,'real_orders':0,'formal_stage_A':'HOLD'}
print(json.dumps(r,sort_keys=True,indent=2))
