"""MRL-01B: Coin Metrics ETH daily price transfer research, private/noncommercial, no trading."""
from pathlib import Path
import csv,datetime as dt,hashlib,json,math,statistics
import numpy as np
P=Path(__file__).resolve().parent
f=json.loads((P/'freeze.json').read_bytes())
raw=(P/Path(f['source']['path']).name).read_bytes()
sha=hashlib.sha256(raw).hexdigest()
assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==f['source']['git_blob_sha']
start=dt.date.fromisoformat(f['dates']['start']); end=dt.date.fromisoformat(f['dates']['holdout_end'])
cut=dt.date.fromisoformat(f['dates']['holdout_start'])
from decimal import Decimal
byday={}
observed=0
for row in csv.DictReader(raw.decode('utf-8-sig').splitlines()):
    observed+=1
    t=dt.datetime.fromisoformat(row['time'].replace('Z','+00:00'))
    assert t.hour==t.minute==t.second==t.microsecond==0
    assert t.utcoffset() is None or t.utcoffset()==dt.timedelta(0)
    day=t.date()
    if not start<=day<=end: continue
    assert day not in byday, 'duplicate date'
    price=Decimal(row['PriceUSD'])
    assert price.is_finite() and price>0, 'nonpositive or invalid price'
    byday[day]=price
dates=[start+dt.timedelta(days=i) for i in range((end-start).days+1)]
assert sorted(byday)==dates, 'missing date in frozen interval'
prices=np.array([float(byday[d]) for d in dates],dtype=np.float64)
returns=np.empty(len(prices)); returns[0]=np.nan
returns[1:]=np.abs(np.diff(np.log(prices)))
idx=[i for i,d in enumerate(dates) if d>=cut]
bl=[];cl=[];first=None
for i in idx:
    history=returns[1:i-1] # final permitted return t-2
    assert len(history)>=20 and np.isfinite(history).all()
    candidate=float(np.median(history[-20:]))
    baseline=float(np.median(history))
    y=float(returns[i])
    bl.append(abs(y-baseline));cl.append(abs(y-candidate))
    if first is None: first={'target_label':str(dates[i]),'last_input_label':str(dates[i-2]),'history_returns':len(history)}
bl=np.array(bl);cl=np.array(cl);delta=bl-cl;n=len(delta)
rng=np.random.default_rng(20261226)
L=20;B=2000;means=[]
for _ in range(B):
    ix=(rng.integers(0,n,size=math.ceil(n/L))[:,None]+np.arange(L)[None,:])%n
    means.append(float(delta[ix.ravel()[:n]].mean()))
lo,hi=np.quantile(means,[.025,.975])
d=float(delta.mean())
status='SUPPORT_SCOPED' if lo>0 else ('REVERSE_SCOPED' if hi<0 else 'UNRESOLVED_SCOPED')
r={'status':status,'scope':'Fixed retrospective vintage, daily reference prices, one asset, no execution or profit claim.',
    'source_sha256':sha,'source_bytes':len(raw),'source_git_blob':f['source']['git_blob_sha'],
    'source_rows':observed,'qualified_frozen_interval_rows':len(dates),'missing_dates':0,'duplicate_dates':0,
    'development_price_labels':sum(x<cut for x in dates),'holdout_targets':n,'first_forecast_boundary':first,
    'last_target_label':str(dates[idx[-1]]),'last_information_label':str(dates[idx[-1]-2]),
    'baseline_mae':float(bl.mean()),'candidate_mae':float(cl.mean()),'mean_paired_loss_advantage':d,
    'relative_mae_change_candidate_vs_baseline':float(cl.mean()/bl.mean()-1),
    'bootstrap_95_percentile_ci':[float(lo),float(hi)],'blocks':L,'replicates':B,'rng_seed':20261226,
    'numpy_version':np.__version__,'method':'Absolute log return median forecast; same t-2 cutoff, no tuning. Circular paired block bootstrap; approximate, assumes suitable dependence, not guaranteed.',
    'limits':['Source labels not certified as-of publication records; revision history unknown','No actual tradable price, execution, cost, capital or PnL','Non-commercial research, no raw price exports','Not Binance or formal M6/M9/Stage A/G2']}
print(json.dumps(r,sort_keys=True,indent=2))
