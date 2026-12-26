"""Actual L2 snapshot observation timing and static depth-cost decomposition.
Minute research probes, sub-minute *arrival latency simulation only*. No real strategy/order.
"""
import json,hashlib,datetime as dt
from pathlib import Path
from decimal import Decimal as D,localcontext,ROUND_DOWN
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
P=Path(__file__).resolve().parent
f=P/"week-BTC-orderbook.parquet";meta=json.loads((P/"week-BTC-orderbook-acquisition.json").read_text())
h=hashlib.sha256()
with f.open("rb") as src:
    for b in iter(lambda:src.read(1024*1024),b""):h.update(b)
assert h.hexdigest()==meta["sha256"]
pf=pq.ParquetFile(f);name_idx=pf.schema_arrow.names.index("received_time")
M=60*10**9;DAY=86400*10**9;DELAYS=(0,1,5);SIZES=(1000,10000,100000,1000000)
def one(day):
    start=int(dt.datetime.fromisoformat(day).replace(tzinfo=dt.timezone.utc).timestamp()*1e9);end=start+DAY
    groups=[]
    for i in range(pf.num_row_groups):
        stats=pf.metadata.row_group(i).column(name_idx).statistics
        if stats is None or not stats.has_min_max or (stats.max>=start-10*10**9 and stats.min<=end+10*10**9):groups.append(i)
    table=pf.read_row_groups(groups,columns=["received_time","event_time","side","price","quantity"])
    R=table["received_time"].to_numpy();E=table["event_time"].to_numpy()*10**6
    starts=np.r_[0,np.flatnonzero((np.diff(R)!=0)|(np.diff(E)!=0))+1];ends=np.r_[starts[1:],len(R)]
    SR=R[starts];SE=E[starts];valid=np.flatnonzero(ends-starts==40)
    order=valid[np.argsort(SR[valid],kind="stable")];times=SR[order];ev=SE[order]
    pairs=[];needed=set();miss={str(d):0 for d in DELAYS}
    for t in range(start+M,end,M):
        pr=int(np.searchsorted(times,t,side="left")-1)
        if pr<0 or ev[pr]>=t or max(t-times[pr],t-ev[pr])>5*10**9:
            for d in DELAYS:miss[str(d)]+=1
            continue
        for d in DELAYS:
            arrival=t+d*10**9;n=int(np.searchsorted(times,arrival,side="left"))
            # Later observable snapshot proxy, not a claimed fill at arrival.
            if n>=len(times) or times[n]-arrival>5*10**9 or ev[n]>times[n] or times[n]-ev[n]>5*10**9:
                miss[str(d)]+=1;continue
            a,b=int(order[pr]),int(order[n])
            pairs.append((t,d,a,b,int(times[n]-arrival)));needed|={a,b}
    seq=sorted(needed);positions=np.concatenate([np.arange(starts[g],ends[g],dtype=np.int64) for g in seq])
    vals=table.select(["side","price","quantity"]).take(pa.array(positions)).to_pydict()
    books={}
    for i,g in enumerate(seq):
        rows=list(zip(vals["side"][i*40:i*40+40],vals["price"][i*40:i*40+40],vals["quantity"][i*40:i*40+40]))
        b=sorted([(D(p),D(q)) for side,p,q in rows if side=="bid"],reverse=True)
        a=sorted([(D(p),D(q)) for side,p,q in rows if side=="ask"])
        assert len(b)==len(a)==20 and all(p>0 and q>0 for p,q in a+b) and b[0][0]<a[0][0]
        books[g]=(b,a)
    stats={str(d):dict(probes=0,unavailable=miss[str(d)],static_queries=0,partial=0,adverse_mid_wait=0,favorable_mid_wait=0,positive_static_price_component=0,identity_checks=0,maximum_next_observation_wait_ms=0) for d in DELAYS}
    with localcontext() as ctx:
        ctx.prec=50
        for t,d,x,y,w in pairs:
            q=stats[str(d)];q["probes"]+=1;q["maximum_next_observation_wait_ms"]=max(q["maximum_next_observation_wait_ms"],w//10**6)
            pb,prior_ask=books[x];b,a=books[y];p0=(pb[0][0]+prior_ask[0][0])/2;p1=(b[0][0]+a[0][0])/2
            for amount in SIZES:
                desired=(D(amount)/p0).quantize(D(".000001"),rounding=ROUND_DOWN);assert desired>0
                for sign,levels in ((1,a),(-1,b)):
                    covered=min(desired,sum(v for p,v in levels));remain=covered;cost=D(0)
                    for price,qty in levels:
                        take=min(remain,qty);cost+=price*take;remain-=take
                        if remain==0:break
                    assert remain==0 and covered>0
                    avg=cost/covered
                    total=sign*(avg-p0)*covered;waiting=sign*(p1-p0)*covered;static=sign*(avg-p1)*covered
                    assert abs(total-(waiting+static))<D("1e-30")
                    q["static_queries"]+=1;q["identity_checks"]+=1;q["partial"]+=int(covered<desired)
                    q["adverse_mid_wait"]+=int(waiting>0);q["favorable_mid_wait"]+=int(waiting<0);q["positive_static_price_component"]+=int(static>0)
    assert all(x["probes"]+x["unavailable"]==1439 for x in stats.values())
    return dict(day=day,minute_research_probes=1439,delay_seconds=stats)
result=[one(d) for d in ("2026-12-04","2026-12-05")]
print(json.dumps(dict(status="L1_ACTUAL_OBSERVATION_WAIT_AND_STATIC_COST_DIAGNOSTIC",days=result,real_orders=0,raw_rows_public=0,scope="Strictly prior reference then next received snapshot after hypothetical arrival, 0/1/5 seconds for execution observation only, full/partial displayed quantity and exact cost identity. Not actual fill probability, queue, or impact; provider-selected sample and known gap day. CryptoHFTData CC BY-NC 4.0."),sort_keys=True,indent=2))
