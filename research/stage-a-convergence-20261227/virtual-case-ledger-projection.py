"""Read existing fixed private case ledger; derive owner-only virtual-account and order proxy read model.
No raw market price/rate rows, real order data or new strategy execution."""
import json,hashlib,sqlite3,math
from pathlib import Path
from fractions import Fraction as F
import backend as B
P=Path(__file__).resolve().parent;db=P/'actual-pipeline-v2-private.sqlite'
assert hashlib.sha256(db.read_bytes()).hexdigest()=='fcd556473ba969d6c58ed142ea41e0c145790f94f988e3f5572ad730faa2b255'
con=sqlite3.connect(f'file:{db}?mode=ro',uri=True);records=con.execute('select payload from outputs order by job,idx').fetchall();con.close()
sources=B.S.read_sources();out=[];checks=0
for (body,) in records:
 x=json.loads(body);r=x['summary'];asset=r['asset'];cap=F(r['capital']);marks,rates=sources[asset]
 rows=B.S.prepare(x['events'],B.S.TIMES,marks,rates);cash=cap;wallet=cap;entry=None;realized=F(0);fees=F(0);funding=F(0);max_exposure=F(0);orders=[];daily=[{'step':0,'qty':0,'cash_over_cap':1,'equity_over_cap':1,'realized_over_cap':0,'unrealized_over_cap':0,'exposure_over_equity':0,'fee_over_cap':0,'funding_over_cap':0}]
 for n,(t,before,q,delta,px,fee,mark,rate,next_rate) in enumerate(rows,1):
  realized_event=F(0)
  if delta:
   cash-=delta*px+fee;wallet-=fee;fees+=fee
   if delta>0:assert entry is None;entry=px
   else:
    assert entry is not None;realized_event=before*(px-entry);realized+=realized_event;wallet+=realized_event;entry=None
   orders.append({'step':n-1,'side':'BUY' if delta>0 else 'SELL','delta_qty':float(delta),'position_after_qty':float(q),'notional_over_cap':float(abs(delta*px)/cap),'fee_over_cap':float(fee/cap),'realized_over_cap':float(realized_event/cap)})
  fund=-q*rate;cash+=fund;wallet+=fund;funding+=fund
  unrl=q*(mark-entry) if q else F(0);nav=cash+q*mark;exp=q*mark/nav
  assert nav==wallet+unrl and nav==cap+realized+unrl-fees+funding and 0<=exp<=1;checks+=3
  max_exposure=max(max_exposure,exp)
  if n%24==0:
   daily.append({'step':n,'qty':float(q),'cash_over_cap':float(cash/cap),'equity_over_cap':float(nav/cap),'realized_over_cap':float(realized/cap),'unrealized_over_cap':float(unrl/cap),'exposure_over_equity':float(exp),'fee_over_cap':float(fees/cap),'funding_over_cap':float(funding/cap)})
 assert len(daily)==15 and len(orders)==r['proxy_order_count'] and entry is None and q==0
 assert F(x['metrics']['return']['value'])==(nav-cap)/cap
 for actual,key in [(fees/cap,'fee_over_cap'),(funding/cap,'funding_over_cap'),(realized/cap,'realized_price_proxy_pnl_over_cap')]:
  assert math.isclose(float(actual),r[key],abs_tol=1e-12,rel_tol=1e-12);checks+=1
 checks+=4
 out.append({'case_id':x['case_id'],'capital':int(cap),'status':'HISTORICAL_VIRTUAL_PRICE_PROXY','qualification':'HOLD','actual_fills':'UNKNOWN','pending_commitment':'NOT_APPLICABLE_IMMEDIATE_PROXY_ONLY','risk_rejected_count':r['risk_rejected_count'],'actual_ledger_events':x['event_count'],'sampled_peak_exposure_over_equity':float(max_exposure),'daily':daily,'orders':orders,'result_sha256':hashlib.sha256(body.encode()).hexdigest()})
assert len(out)==len(set(v['case_id'] for v in out))==64 and sum(len(v['orders']) for v in out)==1248 and sum(v['actual_ledger_events'] for v in out)==22752
result={'source_ref':'1d2a8d70df0a4dc9ea9a688f2edc0b864185c613','window_start_utc':'2026-09-10T00:00:00Z','rows':out}
payload=(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n').encode()
(P/'virtual-case-ledger-projection-private.json').write_bytes(payload)
print(json.dumps({'cases':len(out),'daily_account_rows':sum(len(x['daily']) for x in out),'proxy_orders':sum(len(x['orders']) for x in out),'actual_ledger_events':sum(x['actual_ledger_events'] for x in out),'independent_fraction_checks':checks,'max_payload_case_bytes':max(len(json.dumps(x)) for x in out),'sha256':hashlib.sha256(payload).hexdigest(),'no_new_cases':True,'raw_market_rows_uploaded':0,'actual_trade_records':0}))
