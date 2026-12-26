"""Bounded real mark-OHLC interval envelope for virtual Binance same-venue books.
Does not infer path ordering, continuous margin, liquidation or fill truth.
"""
import csv,io,sqlite3,zipfile,hashlib,json
from pathlib import Path
from fractions import Fraction as F
P=Path(__file__).parent
root=P.parent.parent;name=root/'df-fr-binance-official-private/um-BTC-mark-1h-Nov.zip'
raw=name.read_bytes();assert hashlib.sha256(raw).hexdigest()=='d70aa5a282b213d105f073af96a99369a88b53c756c5acd790872acd139876d9'
with zipfile.ZipFile(io.BytesIO(raw)) as z:
 bars={int(x['open_time'])*10**6:x for x in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0])))}
assert len(bars)==720
db=sqlite3.connect((P/'typed.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
H=3600*10**9;results=[];checks=0;violations=0
for (key,) in db.execute("select distinct scenario from event where scope='BN_HOURLY'"):
 events=db.execute("select time_ns,event_kind,mark,qty,fee,fund,pos,cash,equity from event where scope='BN_HOURLY' and scenario=? order by seq",(key,)).fetchall()
 by={}
 for r in events:by.setdefault(r[0]//H*H,[]).append(r)
 assert set(by)==set(bars)
 start=F(key.split(':')[0]);min_ratio=F(1);max_sampled_loss=F(0);max_interval_loss=F(0);peak=peak_interval=start
 for t,r in sorted(by.items()):
  hi,lo,op,cl=[F(bars[t][x]) for x in ('high','low','open','close')]
  assert 0<lo<=op<=hi and lo<=cl<=hi
  mark_rows=[x for x in r if x[1]=='TARGET_OR_VALUATION'];assert len(mark_rows)==1 and F(mark_rows[0][2])==op
  pos=F(mark_rows[0][6]);cashes=[F(x[7]) for x in r];positions={F(x[6]) for x in r};assert positions=={pos},'within-hour position ambiguity'
  # All simultaneous funding/valuation values accompanied by hypothetical ledger state.
  # Bound by min/max observed cash and OHLC extremes, separately include actual associated funding marks if outside hourly mark range.
  prices=[lo,hi]+[F(x[2]) for x in r if x[1]=='FUNDING'];low,high=min(prices),max(prices)
  bound_lo=min(cashes)+min(pos*low,pos*high);bound_hi=max(cashes)+max(pos*low,pos*high)
  assert all(bound_lo<=F(x[8])+F('1e-30') and F(x[8])-F('1e-30')<=bound_hi for x in r);checks+=len(r)
  for x in r:
   equity=F(x[8]);peak=max(peak,equity);max_sampled_loss=max(max_sampled_loss,(peak-equity)/peak)
  # Upper envelope assumes extrema may occur in adverse order (not observed).
  peak_interval=max(peak_interval,bound_hi);max_interval_loss=max(max_interval_loss,(peak_interval-bound_lo)/peak_interval)
  min_ratio=min(min_ratio,bound_lo/start)
  violations+=int(bound_lo<=0)
 assert max_interval_loss>=max_sampled_loss
 if ':flat:' in key:assert max_interval_loss==max_sampled_loss==0
 results.append(dict(scenario=key,event_sampled_drawdown=float(max_sampled_loss),intrahour_adverse_order_upper_envelope=float(max_interval_loss),min_equity_lower_envelope_to_initial=float(min_ratio)))
db.close()
assert len(results)==32
out=dict(status='L1_OHLC_RISK_ENVELOPE',scenarios=32,event_containment_checks=checks,interval_checks=32*720,strictly_wider_drawdown_envelope_scenarios=sum(x['intrahour_adverse_order_upper_envelope']>x['event_sampled_drawdown'] for x in results),zero_or_negative_equity_lower_envelope_intervals=violations,flat_controls=8,real_orders=0,scope='Conservative combination of actual mark OHLC extremes and observed virtual cash states; not realized intrahour drawdown, exchange liquidation eligibility or actual execution. Intrahour path ordering unknown.')
(P/'risk-envelope-private.json').write_text(json.dumps(results,indent=2));print(json.dumps(out,indent=2,sort_keys=True))
