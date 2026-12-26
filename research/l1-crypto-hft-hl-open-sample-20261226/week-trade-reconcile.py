"""Third-party public trade sample vs independent official hourly candles, no trade execution."""
import hashlib,json,math
from pathlib import Path
from decimal import Decimal as D,localcontext
from collections import defaultdict
import numpy as np
import pyarrow.parquet as pq
P=Path(__file__).resolve().parent
meta=json.loads((P/"week-reference-acquisition.json").read_bytes())
pin=next(x["sha256"] for x in meta if x["kind"]=="week_trade")
f=P/"week-BTC-trades.parquet";assert hashlib.sha256(f.read_bytes()).hexdigest()==pin
pf=pq.ParquetFile(f);hour={};ids=[];last=None;reg=0;recv_reg=0;prev_recv=None;negative_delay=0;rows=0
with localcontext() as ctx:
    ctx.prec=50
    for batch in pf.iter_batches(columns=["trade_id","trade_time","received_time","price","quantity","symbol"],batch_size=65536):
        a=batch.to_pydict()
        for n,t,rt,p,q,s in zip(a["trade_id"],a["trade_time"],a["received_time"],a["price"],a["quantity"],a["symbol"]):
            assert s=="BTC";px,sz=D(p),D(q);assert px>0 and sz>0
            reg+=int(last is not None and t<last);recv_reg+=int(prev_recv is not None and rt<prev_recv);last=t;prev_recv=rt
            negative_delay+=int(rt<t*10**6);h=t//3600000*3600000;ids.append(n);rows+=1
            if h not in hour:hour[h]=[px,px,px,px,sz,1]
            else:
                z=hour[h];z[1]=max(z[1],px);z[2]=min(z[2],px);z[3]=px;z[4]+=sz;z[5]+=1
assert rows==pf.metadata.num_rows and len(hour)==168
assert np.unique(np.array(ids,dtype=np.int64)).size==rows
raw=(P/"official-candle-BTC-week.json").read_bytes()
assert hashlib.sha256(raw).hexdigest()==next(x["sha256"] for x in meta if x["kind"]=="candle")
official={x["t"]:x for x in json.loads(raw)};assert set(official)==set(hour)
matches={k:0 for k in ("o","h","l","c","v","n")};count=volume=D(0);official_n=0;actual_n=0;reported_v=D(0);actual_v=D(0)
for t,x in sorted(official.items()):
    actual=hour[t]
    for k,v in zip(("o","h","l","c","v","n"),actual):
        matches[k]+=int(v==(int(x[k]) if k=="n" else D(x[k])))
    official_n+=int(x["n"]);actual_n+=actual[5];reported_v+=D(x["v"]);actual_v+=actual[4]
print(json.dumps(dict(status="L1_THIRD_PARTY_OFFICIAL_WEEK_TRADE_RECONCILIATION",source_rows=rows,unique_trade_ids=rows,trade_time_regressions=reg,received_time_regressions=recv_reg,received_before_trade=negative_delay,official_hours=len(official),field_exact_matching_hours=matches,official_trade_count=official_n,source_trade_count=actual_n,trade_count_fraction=float(D(actual_n)/D(official_n)),volume_fraction=float(actual_v/reported_v),source_sha256=pin,raw_rows_public=0,real_orders=0,scope="CryptoHFTData CC BY-NC 4.0 full supplied week, including provider-disclosed gaps; independent official candles used for count/volume/OHLC reconciliation; source row ordering and incomplete observations not guaranteed exact fills."),sort_keys=True,indent=2))
