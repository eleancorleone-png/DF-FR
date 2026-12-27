"""Fixed already-observed research paths: conditional declared fee tier and conservative margin envelope.
No strategy re-execution, no live account or actual historical margin claim."""
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D
import json,hashlib,sqlite3,importlib.util,collections
P=Path(__file__).resolve().parent
BASE=P.parent/'stage-a-convergence-20261226'
def sha(b):return hashlib.sha256(b).hexdigest()
def imp(f,expected,n):
 p=BASE/f;assert sha(p.read_bytes())==expected
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
E=imp('kraken-cost-funded-integration.py','f0b4e43a5ba23db658308cb85c573decb990864a7017ca4c4374fae83bc13f7f','engine')
R=imp('funding-timestamp-statistics-export.py','8603d6e9e6736539c127f0d1749d004f8bc9e33a2146e8d951a365b1a0cf6b6e','ref')
A=imp('kraken-funding-fee-adapter.py','ea549409288a8625e54400edac89d7ed63bfaab5477871caed2841b6a882c6f4','declared_fee')
dbp=BASE/'integrated-cost-ledger-private.sqlite';assert sha(dbp.read_bytes())=='5a335a2dfa117b5f8ff04b0099d99ebfeb0c7219506bc8f0f903d16c06cb0065'
raw=(BASE/'integrated-cost-funding-summary.json').read_bytes();assert sha(raw)=='7fd6e81cd89db9fe87e4158b4370908766851341f7bb82c981268af29d40de74';prior=json.loads(raw)
data={a:E.load(a) for a in E.SPECS};sources=R.read_sources()
d=sqlite3.connect(f'file:{dbp}?mode=ro',uri=True)
out=[];check=0
try:
 for x in prior['results']:
  a=x['asset'];cap=F(x['capital']);case=f"{a}-{x['capital']}-{x['mode']}-{x['policy']}"
  records=d.execute('select t,k,body from e where c=? order by t,k',(case,)).fetchall()
  rows=R.prepare(records,R.TIMES,*sources[a]);cash=cap
  min_margin=cap;upper_aop=cap;turn=F(0);fees=[]
  for t,before,q,delta,px,fee,mark,r,rn in rows:
   bar=data[a]['mark'][t];op,lo,hi=map(F,(bar['open'],bar['low'],bar['high']))
   assert lo<=op<=hi and lo<=mark<=hi
   # Prior position at observed mark open, before proxy order.
   pre=cash+before*op
   min_margin=min(min_margin,pre-before*op)
   upper_aop=max(upper_aop,pre)
   if delta:
    notional=abs(delta)*px;fees.append((t,turn,notional,fee));turn+=notional;cash-=delta*px+fee
   before_funding=cash;cash-=q*r
   lower=min(before_funding,cash)+q*lo;upper=q*hi
   upper_aop=max(upper_aop,max(before_funding,cash)+q*hi)
   min_margin=min(min_margin,lower-upper)
   assert cash+q*mark>0
   check+=3
  assert q==0
  assert abs(float((cash-cap)/cap)-x['net_return_proxy'])<1e-11
  # Deliberately conditional virtual assumption, not venue AOP calculation.
  # Only existing adapter's declared scope; no automatic VIP or current-to-past inference.
  conditional_fee_matches=0;scope_rejected=0
  for t,turn_before,notional,fee in fees:
   try:rate=A.published_fee('KRAKEN_LINEAR_'+a,t,D(upper_aop.numerator)/D(upper_aop.denominator),D(turn_before.numerator)/D(turn_before.denominator),D(0))
   except ValueError:scope_rejected+=1;continue
   assert F(rate)*notional==fee;conditional_fee_matches+=1
   check+=1
  out.append({'asset':a,'capital':x['capital'],'mode':x['mode'],'policy':x['policy'],'proxy_orders':len(fees),'conditional_declared_tier1_fee_matches':conditional_fee_matches,'fee_scope_rejections':scope_rejected,'fee_scope':'NOT_APPLICABLE_NO_ORDERS' if not fees else 'CONDITIONAL_DECLARED_TIER1' if conditional_fee_matches==len(fees) else 'UNKNOWN_HISTORICAL_TIER','virtual_upper_equity_proxy_usd':float(upper_aop),'max_path_turnover_usd':float(turn),'conservative_100pct_margin_surplus_over_cap':float(min_margin/cap),'conservative_100pct_nonbinding':min_margin>0})
finally:d.close()
summary={'status':'SCOPED_EXISTING_HISTORICAL_RULE_APPLICABILITY_ENVELOPE','cases':len(out),'hours_per_case':len(R.TIMES),'independent_checks':check,'fee_matches':sum(r['conditional_declared_tier1_fee_matches'] for r in out),'fee_scope_rejections':sum(r['fee_scope_rejections'] for r in out),'fee_scope_counts':dict(collections.Counter(r['fee_scope'] for r in out)),'nonbinding_100pct_conservative_cases':sum(r['conservative_100pct_nonbinding'] for r in out),'lowest_conservative_100pct_margin_surplus_over_cap':min(r['conservative_100pct_margin_surplus_over_cap'] for r in out),'cases_detail':out,'scope':'Fixed past price proxy only. Conditional Tier1 uses dated published base rate + declared zero spot/external activity and conservative virtual equity upper proxy, not actual exchange AOP or fees. 100% gross margin envelope uses both pre-order mark-open and post-proxy lower cash+mark-low versus unconditional upper mark-high exposure; only proves no margin constraint material in these particular sampled virtual paths under the modeled timing, not historical venue IM/MM, actual queue, gap path, or liquidation truth. BTC-only declared fee adapter scope; ETH and larger fees remain hypothetical/HOLD. No new executions or strategies.','qualified_strategies':0,'real_orders':0,'raw_rows_public':0}
(P/'historical-rule-scope-summary.json').write_text(json.dumps(summary,sort_keys=True,indent=2));print(json.dumps({k:v for k,v in summary.items() if k!='cases_detail'},indent=2))
