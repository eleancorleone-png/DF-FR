"""Real historical mark prices, hypothetical margin sensitivities only.
No account API, no actual exchange tier/fee/liq model; no trading recommendation.
"""
import csv,io,json,sqlite3,zipfile,hashlib
from pathlib import Path
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
from collections import Counter
from nautilus_trader.model import AccountState,AccountBalance,AccountType,AccountId,Currency,Money,MarginAccount,CryptoPerpetual,InstrumentId,Symbol,Price,Quantity
from nautilus_trader.core import UUID4
from nautilus_trader import __version__
P=Path(__file__).resolve().parent;root=P.parent.parent
raw=(root/'df-fr-binance-official-private/um-BTC-mark-1h-Nov.zip').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='d70aa5a282b213d105f073af96a99369a88b53c756c5acd790872acd139876d9'
with zipfile.ZipFile(io.BytesIO(raw)) as z:
 bars={int(x['open_time'])*10**6:x for x in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0])))}
assert len(bars)==720
u=Currency.from_str('USDT');b=Currency.from_str('BTC')
a=MarginAccount(AccountState(AccountId('SIM-001'),AccountType.MARGIN,[AccountBalance(Money(100000,u),Money(0,u),Money(100000,u))],[],False,UUID4(),0,0,u),True)
iid=InstrumentId.from_str('BTCUSDT-PERP.SIM')
def instrument(rate):
 return CryptoPerpetual(iid,Symbol('BTCUSDT'),b,u,u,False,8,6,Price.from_str('0.00000001'),Quantity.from_str('0.000001'),0,0,margin_init=D('.1'),margin_maint=D(rate))
# Deliberately hypothetical rates, not historical Binance maintenance tiers.
rates=['.005','.02','.05']; models={r:instrument(r) for r in rates}
a.set_leverage(iid,D(1))
def amount(m):return D(str(m).split()[0])
def native(q,p,r):
 q=abs(q)
 assert q==q.quantize(D('.000001')) and p==p.quantize(D('.00000001'))
 actual=amount(a.calculate_maintenance_margin(models[r],Quantity.from_str(f'{q:.6f}'),Price.from_str(f'{p:.8f}')))
 # Exact Fraction oracle, independent from native engine precision.
 expected=F(q)*F(p)*F(r)
 assert abs(F(actual)-expected)<=F('0.00000002')
 return actual
# Guard against using the engine's leveraged default as a fixed maintenance ratio.
fixture=[]
for l in (1,2,5):
 a.set_leverage(iid,D(l));m=amount(a.calculate_maintenance_margin(models['.02'],Quantity.from_str('1.000000'),Price.from_str('100000.00000000')))
 assert m==D(2000)/D(l);fixture.append(str(m))
a.set_leverage(iid,D(1))
# Synthetic controls: actual fixed formula can distinguish positive and negative buffers.
assert native(D('1'),D('100000'),'.02')==D(2000)
assert D(2001)-native(D('1'),D('100000'),'.02')>0 and D(1999)-native(D('1'),D('100000'),'.02')<0
db=sqlite3.connect((P/'typed.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
checks=0;counts=Counter();observations=[];H=3600*10**9
with localcontext() as ctx:
 ctx.prec=45
 for (key,) in db.execute("select distinct scenario from event where scope='BN_HOURLY'"):
  start=D(key.split(':')[0]);by={}
  for t,m,pos,cash,kind in db.execute("select time_ns,mark,pos,cash,event_kind from event where scope='BN_HOURLY' and scenario=? order by seq",(key,)):by.setdefault(t//H*H,[]).append((t,D(m),D(pos),D(cash),kind))
  assert set(by)==set(bars)
  summary={}
  for r in rates:
   for retain in (D(1),D('.15'),D('.05')):
    breaches=0;uncertain=0
    for t,rows in sorted(by.items()):
     pos=rows[0][2];assert all(x[2]==pos for x in rows)
     prices=[D(bars[t][k]) for k in ('low','high')]+[x[1] for x in rows if x[4]=='FUNDING']
     low,high=min(prices),max(prices)
     # Counterfactual collateral reduction is applied to a frozen position/cash path,
     # not a feasible re-trading or leverage simulation.
     cashmin=min(x[3] for x in rows)-start*(1-retain);cashmax=max(x[3] for x in rows)-start*(1-retain)
     # With fixed rate m, equity minus requirement is affine in price.
     margins=[native(pos,p,r) for p in (low,high)];checks+=2
     lo=min(cashmin+pos*p-m for p,m in zip((low,high),margins))
     hi=max(cashmax+pos*p-m for p,m in zip((low,high),margins))
     exactlo=min(F(cashmin)+F(pos)*F(p)-abs(F(pos))*F(p)*F(r) for p in (low,high))
     exacthi=max(F(cashmax)+F(pos)*F(p)-abs(F(pos))*F(p)*F(r) for p in (low,high))
     assert abs(F(lo)-exactlo)<=F('0.00000002') and abs(F(hi)-exacthi)<=F('0.00000002')
     # Conservative classification: exact arithmetic is authoritative near boundaries.
     if exacthi<0:breaches+=1
     elif exactlo<=0:uncertain+=1
    counts[f'{r}:{retain}:definite_negative_proxy_intervals']+=breaches
    counts[f'{r}:{retain}:possible_threshold_proxy_intervals']+=uncertain
    if ':flat:' in key:assert breaches==uncertain==0
    summary[f'{r}:{retain}']=[breaches,uncertain]
  observations.append(dict(scenario=key,counterfactual_counts=summary))
db.close()
assert len(observations)==32 and checks==32*3*3*720*2
(P/'native-margin-private-result.json').write_text(json.dumps(observations,sort_keys=True))
print(json.dumps(dict(status='L1_NATIVE_HYPOTHETICAL_MARGIN_ENVELOPE',native_version=__version__,scenarios=32,rate_arms=3,collateral_arms=3,intervals=checks//2,native_fraction_checks=checks,flat_controls=8,proxy_counts=dict(counts),native_leverage_fixture=fixture,real_orders=0,historical_margin_schedule='UNKNOWN; documented bracket endpoint USER_DATA, no account access',limits='Hypothetical fixed maintenance rate and frozen-path collateral reduction on historical price interval; not realized exchange liquidation, strategy, actual leverage performance or continuous risk.'),indent=2,sort_keys=True))

