"""No new data acquisition. Fixed variance-proxy benchmark cross-venue diagnostic."""
import hashlib,json
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
raw=(P/"ohlc.json").read_bytes()
assert hashlib.sha256(raw).hexdigest()=="e36666022c57a80680acee708e83902b8c6cd3a3cc7184d836ddcfa1482ae812"
rows=json.loads(raw)["result"]["XXBTZUSD"][:-1];assert len(rows)==720
assert all(b[0]-a[0]==3600 for a,b in zip(rows,rows[1:]))
groups={}
for x in rows:groups.setdefault(x[0]//86400,[]).append(x)
rv=[];days=[]
for day,g in sorted(groups.items()):
    if len(g)!=24:continue
    assert g[0][0]==day*86400
    a=np.array([[float(x[1]),float(x[4])] for x in g])
    assert (a>0).all() and np.isfinite(a).all()
    rv.append(float(np.square(np.log(a[:,1]/a[:,0])).sum()));days.append(day)
assert len(rv)==29 and all(v>0 for v in rv) and all(b-a==1 for a,b in zip(days,days[1:]))
rv=np.array(rv)
# Freeze first half, exclude one full day immediately preceding test cutoff.
cut=14;prior=float(rv[:cut-1].mean())
def qlike(y,p):
    r=y/p;return r-np.log(r)-1
losses=[];checks=0
for t in range(cut,len(rv)):
    s=rv[t-8:t-1];week=float(s.mean())
    assert len(s)==7
    altered=rv.copy();altered[t-1:]*=10
    assert week==float(altered[t-8:t-1].mean());checks+=1
    a=qlike(rv[t],prior);b=qlike(rv[t],week)
    losses.append((a,b,(rv[t]-prior)**2,(rv[t]-week)**2))
z=np.array(losses)
assert np.isfinite(z).all() and (z>=0).all()
print(json.dumps(dict(status="L1_CROSS_VENUE_VARIANCE_PROXY",full_days=len(rv),test_days=len(z),suffix_mutation_checks=checks,week_better_qlike_days=int(sum(z[:,1]<z[:,0])),week_qlike_delta=float(np.mean(z[:,1]-z[:,0])),week_rmse_delta=float(np.sqrt(z[:,3].mean())-np.sqrt(z[:,2].mean())),real_orders=0,scope="Existing Kraken XBTUSD hourly vintage; non-overlapping UTC-day proxy sum of hourly log open-close squares; cutoff fixed by position prior to reading derived scores; shares underlying asset/time regime with other data; not independent prospective confirmation."),sort_keys=True,indent=2))

