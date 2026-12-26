"""Fixed same 4 native streamed jobs: spawn-isolated 1/2/4 actual workers, exact output comparison.
No fork of native runtime and no parallel same-process engines. User's ordinary authorized cloud only.
"""
from pathlib import Path
import json,hashlib,os,time,multiprocessing as mp,importlib.util
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
from decimal import Decimal as D
P=Path(__file__).resolve().parent;SRC=P/"native-week-5s-streaming-probe.py"
PIN="169c51eb5143fff567135413f4727f2136e59ca30098d6c3555c46913c0739bc"
PLAN="d7ad5c8c04d984244adb7d96b5bb0d67d0bb8090bd7081b41b221d167cf387dd"
M=None
def init():
 global M
 assert hashlib.sha256(SRC.read_bytes()).hexdigest()==PIN
 spec=importlib.util.spec_from_file_location("native_stream_fixed_worker",SRC);M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
def task(policy,capital):
 start=time.perf_counter();r=M.run(policy,D(capital));a=M.audit(r)
 return dict(result=r,pid=os.getpid(),elapsed=time.perf_counter()-start,audited=a["events_checked"])
def rss(pid):
 try:
  with open(f"/proc/{pid}/status") as f:
   for l in f:
    if l.startswith("VmRSS:"):return int(l.split()[1])
 except (FileNotFoundError,ProcessLookupError):return 0
 return 0
def main():
 raw=(P/"freeze-native-streaming-parallel.json").read_bytes();assert hashlib.sha256(raw).hexdigest()==PLAN;plan=json.loads(raw);jobs=[(x["policy"],str(x["capital"])) for x in plan["fixed_jobs"]];assert len(jobs)==4
 expected={}
 for f in (P/"native-100-job-panel-private").glob("*.json"):
  x=json.loads(f.read_bytes());key=(x["policy"],x["cap"])
  if key in jobs:assert x["status"]=="AUDITED";expected[key]=x["result"]
 assert len(expected)==4
 summary=[];out=[]
 for w in (1,2,4):
  st=time.perf_counter();errors=[];results=[];peak=0;ctx=mp.get_context("spawn")
  with ProcessPoolExecutor(max_workers=w,mp_context=ctx,initializer=init) as pool:
   fs={pool.submit(task,p,c):(p,c) for p,c in jobs}
   pending=set(fs)
   while pending:
    done,pending=wait(pending,timeout=1,return_when=FIRST_COMPLETED)
    peak=max(peak,rss(os.getpid())+sum(rss(p.pid) for p in mp.active_children() if p.pid is not None))
    if peak>8*1024*1024:
     for p in mp.active_children():p.terminate()
     for f in pending:f.cancel()
     errors.append(dict(reason="RESOURCE_GUARD_8G"));break
    for f in done:
     try:
      r=f.result();key=fs[f];assert r["result"]==expected[key]
      results.append(r)
     except Exception as e:errors.append(dict(job=fs[f],reason=type(e).__name__,detail=str(e)[:160]))
  elapsed=time.perf_counter()-st;out.extend(dict(workers=w,**r) for r in results)
  summary.append(dict(requested_workers=w,actual_worker_processes=len({r["pid"] for r in results}),planned=4,completed_exact=len(results),errors=len(errors),source_book_callbacks=sum(r["result"]["dense_book_count"] for r in results),elapsed_seconds=elapsed,aggregate_rss_peak_kib_sampled=peak,task_seconds=[r["elapsed"] for r in results]))
  # Progress is a local durable receipt, not a user report.
  (P/"native-streaming-parallel-progress.json").write_text(json.dumps(summary,sort_keys=True,indent=2))
  print("actual workers",w,"completed",len(results),"errors",len(errors),flush=True)
  if errors:break
 base=summary[0]["elapsed_seconds"]
 for q in summary:q["observed_speedup_vs_1"]=base/q["elapsed_seconds"]
 (P/"native-streaming-parallel-results-private.json").write_text(json.dumps(out,sort_keys=True))
 print(json.dumps(dict(status="L1_NATIVE_STREAMING_REAL_1_2_4_PROCESS_PANEL" if len(summary)==3 and all(x["completed_exact"]==4 for x in summary) else "L1_PARTIAL_NATIVE_STREAMING_PARALLEL_PANEL",arms=summary,raw_rows_public=0,real_orders=0,scope="Same four full virtual market-data jobs, actual spawn process isolation, exact match against 100-job baseline, OS caches and concurrent host conditions uncontrolled, RSS sampled, not formal 100-job parallel/cold-warm acceptance."),sort_keys=True,indent=2))
if __name__=="__main__":main()
