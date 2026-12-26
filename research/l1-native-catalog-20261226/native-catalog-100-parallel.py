"""Actual four spawn-worker native Parquet streaming execution of same frozen 100 jobs.
Worker-level read-only catalog, no result reuse; compare exact full outputs to first run.
"""
from pathlib import Path
import hashlib,json,os,time,math,multiprocessing as mp,importlib.util
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
from decimal import Decimal as D
P=Path(__file__).resolve().parent;SRC=P/"native-week-5s-catalog-probe.py";PIN="d926fff72ef9d306ee6cacb3588a6858e3aefac3c1ac72f8c379faae1b962308";M=None
def init():
 global M
 assert hashlib.sha256(SRC.read_bytes()).hexdigest()==PIN
 spec=importlib.util.spec_from_file_location("native_catalog_fixed_worker",SRC);M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
def task(p,c):
 st=time.perf_counter();r=M.run(p,D(c));a=M.audit(r)
 return dict(result=r,pid=os.getpid(),elapsed=time.perf_counter()-st,independent_checks=a["events_checked"])
def rss(pid):
 try:
  with open(f"/proc/{pid}/status") as f:
   for l in f:
    if l.startswith("VmRSS:"):return int(l.split()[1])
 except (FileNotFoundError,ProcessLookupError):return 0
 return 0
def main():
 raw=(P/"freeze-native-catalog-100-parallel.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="67acc944f9d89c7917bd6709d73b2f2f437199954b824160bee321e1ab8289d6"
 plan=(P/"freeze-100-jobs.json").read_bytes();assert hashlib.sha256(plan).hexdigest()=="6a77278374bf4b6f11c088492609713f09906b8484d29b9c4e303167a52b406b"
 j=json.loads(plan);jobs=[(p,str(c)) for p in j["policy"] for c in j["virtual_initial_capital"]];assert len(jobs)==100
 expected={}
 for f in (P/"native-100-job-panel-private").glob("*.json"):
  x=json.loads(f.read_bytes());assert x["status"]=="AUDITED";expected[(x["policy"],x["cap"])]=x["result"]
 assert set(expected)==set(jobs)
 smoke=[("trend","1000"),("trend","1000000"),("reversion","1000"),("reversion","1000000")];assert all(x in jobs for x in smoke)
 others=[x for x in jobs if x not in smoke];root=P/"native-catalog-parallel-100-private";root.mkdir(mode=0o700,exist_ok=False)
 st=time.perf_counter();peak=0;records=[];errors=[];worker_ids=set();smoke_seconds=None
 def batch_run(pool,items):
  nonlocal peak
  futures={pool.submit(task,p,c):(p,c) for p,c in items};pending=set(futures)
  while pending:
   done,pending=wait(pending,timeout=1,return_when=FIRST_COMPLETED)
   peak=max(peak,rss(os.getpid())+sum(rss(p.pid) for p in mp.active_children() if p.pid))
   if peak>8*1024*1024:
    for p in mp.active_children():p.terminate()
    for q in pending:q.cancel()
    errors.append(dict(reason="RESOURCE_GUARD_8G"));break
   for f in done:
    key=futures[f]
    try:
     r=f.result();assert r["result"]==expected[key];worker_ids.add(r["pid"]);records.append(r)
     of=root/(f"{key[0]}-{key[1]}.json");safe={k:v for k,v in r.items() if k!="pid"}
     with of.open("x") as o:json.dump(safe,o,sort_keys=True,separators=(",",":"));o.flush();os.fsync(o.fileno())
     if len(records)%10==0:print("actual catalog panel",len(records),"exact",flush=True)
    except Exception as e:errors.append(dict(job=key,reason=type(e).__name__,detail=str(e)[:120]))
 with ProcessPoolExecutor(max_workers=4,mp_context=mp.get_context("spawn"),initializer=init) as pool:
  batch_run(pool,smoke);smoke_seconds=time.perf_counter()-st
  print("actual 4-worker smoke",len(records),"failures",len(errors),flush=True)
  if not errors and len(records)==4:batch_run(pool,others)
 elapsed=time.perf_counter()-st;ts=sorted(r["elapsed"] for r in records)
 files=[]
 for f in sorted(root.glob("*.json")):files.append((f.name,hashlib.sha256(f.read_bytes()).hexdigest()))
 final=dict(status="L1_NATIVE_CATALOG_FOUR_WORKER_100_ACTUAL_EXACT" if len(records)==100 and not errors else "L1_PARTIAL_NATIVE_CATALOG_PARALLEL",planned=100,completed_exact=len(records),actual_distinct_worker_processes=len(worker_ids),failed=len(errors),error_details=errors,smoke_seconds=smoke_seconds,elapsed_seconds=elapsed,aggregate_peak_rss_kib_sampled=peak,actual_book_callbacks=sum(r["result"]["dense_book_count"] for r in records),actual_virtual_orders=sum(len(r["result"]["orders"]) for r in records),actual_virtual_fills=sum(len(r["result"]["fills"]) for r in records),independent_audit_checks=sum(r["independent_checks"] for r in records),p50_task_seconds=ts[math.ceil(len(ts)*.5)-1] if ts else None,p95_task_seconds=ts[math.ceil(len(ts)*.95)-1] if ts else None,private_result_index_sha256=hashlib.sha256(json.dumps(files,separators=(",",":")).encode()).hexdigest(),raw_rows_public=0,real_orders=0,scope="100 actual previously fixed jobs rerun, four spawn worker processes; every native path exactly compared against prior cached sequential baseline. Read-only mature catalog streaming. Different loader, OS caches uncontrolled, sampled RSS, no formal historical market or L3 performance acceptance.")
 (P/"native-catalog-100-parallel-summary.json").write_text(json.dumps(final,sort_keys=True,indent=2));print(json.dumps(final,sort_keys=True,indent=2))
if __name__=="__main__":main()
