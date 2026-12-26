"""Four independent exact Decimal research ledgers, actual minute price/funding proxies.
Measure 1/2/4 CPU workers with fixed tasks; no live account or trading.
"""
import hashlib,zipfile,io,csv,json,sqlite3,datetime as dt,math,time,gzip,os,resource
from decimal import Decimal as D,localcontext,ROUND_DOWN
from fractions import Fraction as F
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
P=Path(__file__).resolve().parent
H=3600000;MIN=60000
LO=int(dt.datetime(2026,1,1,tzinfo=dt.timezone.utc).timestamp())*1000
HI=int(dt.datetime(2026,4,1,tzinfo=dt.timezone.utc).timestamp())*1000
GLOBAL={}
TASKS=((0,0),(250,1),(500,0),(750,1))
def ro(n):return sqlite3.connect((P/n).resolve().as_uri()+"?mode=ro",uri=True)
def load():
    manifest=json.loads((P/"minute-panel-private-manifest.json").read_text());data={"klines":{},"markPriceKlines":{}}
    for x in manifest:
        raw=(P/(x["kind"]+f'-BTCUSDT-1m-{x["month"]}.zip')).read_bytes();assert hashlib.sha256(raw).hexdigest()==x["sha256"]
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            for r in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]))):
                t=int(r["open_time"]);assert t not in data[x["kind"]];data[x["kind"]][t]=D(r["open"])
    times=sorted(data["klines"]);assert times==list(range(LO,HI,MIN)) and set(times)==set(data["markPriceKlines"])
    db=ro("year-private.sqlite");hours={t:D(c) for t,c in db.execute("select ts_ms,close from bar where symbol='BTCUSDT' and ts_ms<?",(HI,))};db.close()
    db=ro("btc-year-funding-private.sqlite");fund={t:(D(r),D(p)) for t,r,p in db.execute("select distinct ts_ms,rate,associated_mark from settlement where ts_ms>=? and ts_ms<?",(LO,HI))};db.close()
    schedule=sorted([(t,1) for t in times]+[(t,0) for t in fund])
    ref=json.loads((P/"minute-fast-load-private-results.json").read_text())
    assert len(schedule)==129870 and len(ref["candidate_parameters"])==1000
    return data,hours,fund,schedule,times[-1],ref
def signal(hours,t,f,l,k):
    e=t-2*H;c=hours[e];old=hours[e-l*H]
    if f=="trend":v=c/old-1
    elif f=="reversal":v=1-c/old
    elif f=="sma":v=c/(sum(hours[e-i*H] for i in range(1,l+1))/l)-1
    else:
        rr=[math.log(float(hours[e-(i-1)*H]/hours[e-i*H])) for i in range(l,0,-1)]
        avg=math.fsum(rr)/len(rr);vol=math.sqrt(math.fsum((x-avg)**2 for x in rr)/len(rr));v=(c/old-1)/(1+D(str(100*vol)))
    return int(v>D(str(k)))
def worker(task):
    idx,arm,folder=task;started=time.perf_counter()
    data,hours,fund,schedule,end,ref=GLOBAL["data"];f,l,k=ref["candidate_parameters"][idx]
    cost=(D(".0005"),D(".0025"))[arm];case=f"candidate-{idx:04d}-fee-{arm}"
    final=Path(folder)/(case+".ndjson.gz");tmp=Path(str(final)+".tmp")
    assert not final.exists() and not tmp.exists()
    digest=hashlib.sha256();cash=peak=D(1000);pos=dd=D(0);cf=F(1000);pf=F(0);orders=0;checks=0
    with localcontext() as ctx,tmp.open("xb") as raw,gzip.GzipFile(fileobj=raw,mode="wb",filename="",mtime=0,compresslevel=1) as stream:
        ctx.prec=55
        for t,kind in schedule:
            qty=v=fee=flow=D(0);px=None
            if kind==0:
                rate,m=fund[t];flow=-pos*m*rate;cash+=flow;cf+=-pf*F(m)*F(rate)
            else:
                m=data["markPriceKlines"][t]
                if (t%H==0 and (t//H)%8!=0) or t==end:
                    px=data["klines"][t];sgn=0 if t==end else signal(hours,t,f,l,k)
                    target=(D(100)*sgn/px).quantize(D(".000001"),rounding=ROUND_DOWN)
                    qty=target-pos;v=qty*px;fee=abs(v)*cost
                    cash-=v+fee;pos+=qty;orders+=int(qty!=0);cf-=F(v)+F(fee);pf+=F(qty)
            eq=cash+pos*m;peak=max(peak,eq);dd=max(dd,(peak-eq)/peak)
            assert abs(F(eq)-(cf+pf*F(m)))<F("1e-30")
            row=(checks,t,kind,str(m),str(px) if px is not None else None,str(qty),str(v),str(fee),str(flow),str(pos),str(cash),str(eq))
            line=(json.dumps(row,separators=(",",":"))+"\n").encode();digest.update(line);stream.write(line);checks+=1
    assert checks==129870 and pos==0 and orders==ref["virtual_order_counts"][arm][idx]
    assert abs(cash/1000-1-D(str(ref["returns"][arm][idx])))<D("1e-8")
    assert abs(dd-D(str(ref["drawdowns"][arm][idx])))<D("1e-8")
    os.replace(tmp,final)
    # Actual reopened gzip payload identity and line count; no data returned publicly.
    dig=hashlib.sha256();count=0
    with gzip.open(final,"rb") as r:
        for line in r:dig.update(line);count+=1
    assert dig.hexdigest()==digest.hexdigest() and count==checks
    return dict(task_id=case,events=checks,virtual_quantity_changes=orders,ledger_sha256=digest.hexdigest(),compressed_bytes=final.stat().st_size,worker_seconds=time.perf_counter()-started,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
def main():
    base=P/"precise-minute-panel-private";base.mkdir(mode=0o700,exist_ok=False)
    t=time.perf_counter();GLOBAL["data"]=load();load_s=time.perf_counter()-t
    results=[];expected=None
    for workers in (1,2,4):
        folder=base/f"w{workers}";folder.mkdir(mode=0o700)
        t=time.perf_counter()
        with ProcessPoolExecutor(max_workers=workers,mp_context=get_context("fork")) as ex:
            rows=list(ex.map(worker,[(idx,arm,str(folder)) for idx,arm in TASKS]))
        seconds=time.perf_counter()-t
        assert len(rows)==4
        signature=[(r["task_id"],r["events"],r["ledger_sha256"],r["virtual_quantity_changes"]) for r in rows]
        if expected is None:expected=signature
        else:assert signature==expected
        results.append(dict(workers=workers,wall_seconds=seconds,shared_load_plus_wall_seconds=load_s+seconds,distinct_tasks=len(rows),events=sum(r["events"] for r in rows),tasks=rows))
        (base/f"w{workers}-receipt.json").write_text(json.dumps(results[-1],sort_keys=True,indent=2))
    print(json.dumps(dict(status="L1_PRECISE_MINUTE_PARALLEL_LEDGER_DIAGNOSTIC",source_load_seconds=load_s,actual_effective_tasks=4,events_per_task=129870,results=results,exact_task_ledger_match=True,worker_4_vs_1_speedup=results[0]["wall_seconds"]/results[2]["wall_seconds"],peak_worker_rss_kib=max(t["peak_rss_kib"] for r in results for t in r["tasks"]),raw_rows_public=0,real_orders=0,scope="Four distinct preselected development candidates, independent full virtual proxy ledgers; fork shared read-only inputs, compressed per-task private outputs, no actual fills, formal M7/M8 scale, cancellation/restart or aggregate simultaneous RSS claim. Binance Vision CC BY-NC-SA 4.0."),sort_keys=True,indent=2))
if __name__=="__main__":main()
