"""100 independent actual-minute virtual proxy exact-ledger tasks, bounded 4 workers.
Persist every terminal task receipt; no automatic retries, no live market activity.
"""
import importlib.util,json,hashlib,time,os,shutil,statistics
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
from multiprocessing import get_context
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("precise",P/"precise-minute-parallel.py")
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
# Fork workers resolve the importable module name for serialization.
import sys
sys.modules["precise"]=p
TASKS=[(i,i//10%2) for i in range(0,1000,10)]
def persist(path,row):
    with path.open("a") as f:
        f.write(json.dumps(row,sort_keys=True,separators=(",",":"))+"\n");f.flush();os.fsync(f.fileno())
def main():
    assert len(TASKS)==100 and len(set(TASKS))==100
    assert shutil.disk_usage(P).free>1_500_000_000
    root=P/"precise-hundred-private";root.mkdir(mode=0o700,exist_ok=False)
    plan=[dict(candidate=i,fee_arm=a) for i,a in TASKS]
    plan_bytes=json.dumps(plan,sort_keys=True,separators=(",",":")).encode()
    (root/"plan.json").write_bytes(plan_bytes)
    beginning=time.perf_counter();p.GLOBAL["data"]=p.load();load_s=time.perf_counter()-beginning
    started=time.perf_counter();results=[]
    with ProcessPoolExecutor(max_workers=4,mp_context=get_context("fork")) as ex:
        fs={ex.submit(p.worker,(i,a,str(root))):(i,a) for i,a in TASKS}
        for fut in as_completed(fs):
            i,a=fs[fut]
            try:
                r=fut.result();r.update(status="COMPLETE",candidate=i,fee_arm=a)
            except Exception as e:
                r=dict(status="FAILED",candidate=i,fee_arm=a,error_type=type(e).__name__,error_message=str(e)[:200])
            persist(root/"receipts.jsonl",r);results.append(r)
            if len(results)%10==0: print(f"terminal_tasks={len(results)} completed={sum(x['status']=='COMPLETE' for x in results)}",flush=True,file=sys.stderr)
    total=time.perf_counter()-beginning;wall=time.perf_counter()-started
    good=[r for r in results if r["status"]=="COMPLETE"];bad=[r for r in results if r["status"]!="COMPLETE"]
    assert len(results)==100
    lat=sorted(r["worker_seconds"] for r in good)
    summary=dict(status="L1_HUNDRED_REAL_MINUTE_PRECISE_PROXY_LEDGER_PANEL",planned=100,complete=len(good),failed=len(bad),failure_types=dict((e,sum(r["error_type"]==e for r in bad)) for e in sorted({r["error_type"] for r in bad})),distinct_ledger_digests=len({r["ledger_sha256"] for r in good}),events_per_complete_task=129870,total_completed_events=sum(r["events"] for r in good),nonzero_virtual_quantity_tasks=sum(r["virtual_quantity_changes"]>0 for r in good),source_load_seconds=load_s,wall_seconds=wall,end_to_end_seconds=total,complete_tasks_per_minute=len(good)*60/total,worker_latency_p50_seconds=statistics.median(lat) if lat else None,worker_latency_p95_seconds=lat[math.ceil(.95*len(lat))-1] if lat else None,peak_worker_rss_kib=max((r["peak_rss_kib"] for r in good),default=0),compressed_ledger_bytes=sum(r["compressed_bytes"] for r in good),workers=4,plan_sha256=hashlib.sha256(plan_bytes).hexdigest(),private_receipts_sha256=hashlib.sha256((root/"receipts.jsonl").read_bytes()).hexdigest(),raw_rows_public=0,real_orders=0,scope="Full per-event virtual price/fee/funding proxy ledgers and exact checksum reopen; four bounded workers; no actual fills, historical fee/queue/liquidation truth, all-condition M7/M8 completion, or strategy promotion. Binance Vision CC BY-NC-SA 4.0.")
    (root/"summary.json").write_text(json.dumps(summary,sort_keys=True,indent=2));print(json.dumps(summary,sort_keys=True,indent=2))
if __name__=="__main__":
    import math
    main()
