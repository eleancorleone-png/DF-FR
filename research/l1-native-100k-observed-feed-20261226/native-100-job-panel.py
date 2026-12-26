"""Frozen 100 independent virtual account workloads; immutable per-task local output and exact audits."""
import time
START=time.perf_counter()
from pathlib import Path
import hashlib,json,importlib.util,os,resource,statistics,math,traceback
from decimal import Decimal as D
P=Path(__file__).resolve().parent;planraw=(P/"freeze-100-jobs.json").read_bytes();assert hashlib.sha256(planraw).hexdigest()=="6a77278374bf4b6f11c088492609713f09906b8484d29b9c4e303167a52b406b"
plan=json.loads(planraw);src=P/"native-week-5s-cached-precision-probe.py";assert hashlib.sha256(src.read_bytes()).hexdigest()=="20f3ef9a0ccbdf665ce023687792693905a21b1dfa5eec83a140d56112b35d96"
spec=importlib.util.spec_from_file_location("fixed_native_precision",src);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
assert len(m.dense_books)==120804;root=P/"native-100-job-panel-private"
root.mkdir(mode=0o700,exist_ok=True);assert root.is_dir();jobs=[(p,D(c)) for p in plan["policy"] for c in plan["virtual_initial_capital"]];assert len(jobs)==len(set(jobs))==100
new=dup=failed=checks=orders=fills=0;paths=set();durations=[];start_loaded=time.perf_counter()
for i,(policy,cap) in enumerate(jobs):
 key=f"{i:03d}-{policy}-{cap}";final=root/(key+".json")
 if final.exists():
  item=json.loads(final.read_bytes());assert item["key"]==key and item["policy"]==policy and item["cap"]==str(cap);dup+=1
 else:
  s=time.perf_counter()
  try:
   r=m.run(policy,cap);a=m.audit(r);assert r["dense_book_count"]==120804
   item=dict(key=key,policy=policy,cap=str(cap),status="AUDITED",result=r,elapsed_seconds=time.perf_counter()-s,phase_timings=m.TIMINGS[-1])
  except Exception as ex:
   item=dict(key=key,policy=policy,cap=str(cap),status="FAILED",error_type=type(ex).__name__,error_line=traceback.extract_tb(ex.__traceback__)[-1].lineno,error=str(ex)[:200],elapsed_seconds=time.perf_counter()-s)
  raw=json.dumps(item,sort_keys=True,separators=(",",":")).encode();tmp=root/(key+".tmp")
  with tmp.open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
  os.link(tmp,final);tmp.unlink();new+=1
  fd=os.open(root,os.O_RDONLY);os.fsync(fd);os.close(fd)
 if item["status"]!="AUDITED":failed+=1
 else:
  r=item["result"];a=m.audit(r);checks+=a["events_checked"];orders+=len(r["orders"]);fills+=len(r["fills"]);durations.append(item["elapsed_seconds"])
  path=[(f["label"],f["side"],f["qty"],f["price"]) for f in r["fills"]];paths.add(hashlib.sha256(json.dumps(path,separators=(",",":")).encode()).hexdigest());assert len(path)>0
 if (i+1)%10==0:print("actual panel checkpoint",i+1,"failures",failed,flush=True)
assert new+dup==100
def perc(p):return sorted(durations)[math.ceil(len(durations)*p)-1] if durations else None
summary=dict(status="L1_NATIVE_100_JOB_PANEL_ACTUAL" if not failed else "L1_PARTIAL_NATIVE_100_JOB_PANEL",planned=100,completed_audited=100-failed,failed=failed,new_actual_tasks_this_run=new,existing_tasks_independently_audited=dup,distinct_executed_quantity_price_paths=len(paths),book_events_per_job=120804,complete_audited_book_callbacks=(100-failed)*120804,actual_virtual_orders=orders,actual_virtual_fills=fills,independent_funding_fill_checks=checks,elapsed_seconds=time.perf_counter()-START,source_prepare_seconds=start_loaded-START,p50_task_seconds=perc(.5),p95_task_seconds=perc(.95),worst_task_seconds=max(durations) if durations else None,peak_process_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,raw_rows_public=0,real_orders=0,scope="100 fixed policy/capital account workloads, one reused immutable native input, distinct quantity/price path count explicitly reported. Each has full native observed-book replay and audit; same provider week, no independent statistical samples, no formal historical fee/settlement truth or L3 M7/M8 acceptance. No result cache reuse.")
(P/"native-100-job-panel-summary.json").write_text(json.dumps(summary,sort_keys=True,indent=2));print(json.dumps(summary,sort_keys=True,indent=2))
