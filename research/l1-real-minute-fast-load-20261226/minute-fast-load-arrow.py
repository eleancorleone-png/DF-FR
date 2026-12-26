"""Actual minute-candle fast-load measurement, development only, virtual price proxies.
Predefined rule families, identical information timing, distinct paths selected without PnL.
No real orders, no actual fills or strategy selection.
"""
import hashlib,zipfile,io,csv,json,sqlite3,time,resource,datetime as dt
from pathlib import Path
import numpy as np
import pyarrow as pa
import pyarrow.csv as pacsv
P=Path(__file__).resolve().parent
STAR=dt.datetime(2026,1,1,tzinfo=dt.timezone.utc);END=dt.datetime(2026,4,1,tzinfo=dt.timezone.utc)
LO=int(STAR.timestamp())*1000;HI=int(END.timestamp())*1000;H=3600000;M=60000
FAMILIES=("trend","reversal","sma","volscaled")
GRID=[(f,l,k) for f in FAMILIES for l in range(6,76) for k in (0.,.0005,.001,.0015,.002,.003,.004)]
def ro(n):return sqlite3.connect((P/n).resolve().as_uri()+"?mode=ro",uri=True)
def load():
    m=json.loads((P/"minute-panel-private-manifest.json").read_text());assert len(m)==6 and all(x["status"]=="VERIFIED" for x in m)
    data={"klines":{},"markPriceKlines":{}}
    for x in m:
        f=P/(x["kind"]+f'-BTCUSDT-1m-{x["month"]}.zip')
        raw=f.read_bytes();assert hashlib.sha256(raw).hexdigest()==x["sha256"]
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            body=z.read(z.namelist()[0])
        table=pacsv.read_csv(pa.py_buffer(body),read_options=pacsv.ReadOptions(use_threads=False),convert_options=pacsv.ConvertOptions(include_columns=["open_time","open"],column_types={"open_time":pa.int64(),"open":pa.float64()}))
        assert table.num_rows==x["rows"] and all(col.null_count==0 for col in table.columns)
        ts=table["open_time"].to_numpy();px=table["open"].to_numpy()
        assert (np.diff(ts)>0).all() and np.isfinite(px).all() and (px>0).all()
        for t,v in zip(ts.tolist(),px.tolist()):
            assert t not in data[x["kind"]]
            data[x["kind"]][t]=v
    times=sorted(set(data["klines"])&set(data["markPriceKlines"]))
    # Only accept fully contiguous panel for this measurement; do not fill gaps.
    if times!=list(range(LO,HI,M)):raise ValueError("ACTUAL_MINUTE_COVERAGE_NOT_CONTIGUOUS")
    db=ro("year-private.sqlite")
    hrs=db.execute("select ts_ms,close from bar where symbol='BTCUSDT' and ts_ms<? order by ts_ms",(HI,)).fetchall();db.close()
    ht=np.array([t for t,c in hrs],dtype=np.int64);hc=np.array([float(c) for t,c in hrs])
    assert (np.diff(ht)==H).all()
    db=ro("btc-year-funding-private.sqlite")
    fund={t:(float(r),float(p)) for t,r,p in db.execute("select distinct ts_ms,rate,associated_mark from settlement where ts_ms>=? and ts_ms<?",(LO,HI))};db.close()
    return data,times,ht,hc,fund
def path_signals(times,ht,c):
    ix={int(t):i for i,t in enumerate(ht)}
    # Actual decisions on hourly boundaries, except funding hours to avoid order/settlement ambiguity.
    ds=[t for t in times if t%H==0 and (t//H)%8!=0]
    mat=[]
    for t in ds:
        i=ix[t]-2;assert i-75>=0
        # Compute each family/lookback once, compare all seven thresholds by broadcast.
        thresholds=np.asarray((0.,.0005,.001,.0015,.002,.003,.004))
        base=[]
        for f in FAMILIES:
            vals=[]
            for l in range(6,76):
                curr=c[i];history=c[i-l:i]
                if f=="trend":v=curr/c[i-l]-1
                elif f=="reversal":v=1-curr/c[i-l]
                elif f=="sma":v=curr/history.mean()-1
                else:v=(curr/c[i-l]-1)/(1+100*np.diff(np.log(c[i-l:i+1])).std())
                vals.append(v)
            base.extend(vals)
        vals=(np.asarray(base)[:,None]>thresholds[None,:]).reshape(-1)
        mat.append(vals)
    mat=np.asarray(mat,dtype=bool);unique={}
    for i in range(len(GRID)):unique.setdefault(np.packbits(mat[:,i]).tobytes(),i)
    selected=list(unique.values())[:1000]
    return ds,mat[:,selected],selected,len(unique)
def main():
    begun=time.perf_counter();data,times,ht,c,fund=load();read_s=time.perf_counter()-begun
    ds,signals,selected,distinct=path_signals(times,ht,c);feature_s=time.perf_counter()-begun-read_s
    assert selected
    mapping={x:i for i,x in enumerate(ds)};n=len(selected);cash=np.full((2,n),1000.);pos=np.zeros_like(cash);peak=cash.copy();dd=np.zeros_like(cash);fees=np.array([.0005,.0025])[:,None];counts=np.zeros((2,n),dtype=np.int64)
    schedule=sorted([(t,1) for t in times]+[(t,0) for t in fund]);last=times[-1]
    start=time.perf_counter()
    for t,kind in schedule:
        if kind==0:
            rate,m=fund[t];cash-=pos*m*rate
        else:
            m=data["markPriceKlines"][t]
            if t in mapping or t==last:
                px=data["klines"][t];sgn=np.zeros(n,dtype=bool) if t==last else signals[mapping[t]]
                target=np.floor(100./px*1e6)/1e6*sgn
                q=target[None,:]-pos;v=q*px;cash-=v+np.abs(v)*fees;pos+=q;counts+=np.abs(q)>1e-12
        eq=cash+pos*m;peak=np.maximum(peak,eq);dd=np.maximum(dd,(peak-eq)/peak)
    assert (np.abs(pos)<1e-12).all() and np.isfinite(cash).all() and np.isfinite(dd).all()
    calc_s=time.perf_counter()-start
    results=dict(candidate_indices=selected,candidate_parameters=[GRID[i] for i in selected],returns=(cash/1000-1).tolist(),drawdowns=dd.tolist(),virtual_order_counts=counts.tolist())
    (P/"minute-fast-load-private-results-arrow.json").write_text(json.dumps(results,sort_keys=True,separators=(",",":")))
    end=time.perf_counter()-begun
    print(json.dumps(dict(status="L1_REAL_MINUTE_FAST_LOAD_ARROW",candidate_grid=len(GRID),distinct_development_decision_paths=distinct,effective_candidates=n,actual_minute_price_pairs=len(times),funding_events=len(fund),events_per_candidate=len(schedule),fee_arms=2,candidate_event_evaluations=n*len(schedule),fee_armed_calculations=2*n*len(schedule),source_parse_seconds=read_s,feature_seconds=feature_s,vectorized_calc_seconds=calc_s,end_to_end_seconds=end,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,raw_rows_public=0,real_orders=0,scope="Single real development panel; double-precision vectorized price/fee/funding proxy, no complete execution ledger, actual fills, strategy selection, repeated cold/warm or formal M7 qualification. Binance Vision CC BY-NC-SA 4.0."),sort_keys=True,indent=2))
if __name__=="__main__":main()
