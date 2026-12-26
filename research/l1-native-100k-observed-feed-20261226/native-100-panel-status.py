"""Read-only actual native queue result projection; no assumed RUNNING heartbeat, no external access."""
import json,hashlib,datetime as dt
from pathlib import Path
P=Path(__file__).resolve().parent;root=P/"native-100-job-panel-private"
raw=(P/"freeze-100-jobs.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="6a77278374bf4b6f11c088492609713f09906b8484d29b9c4e303167a52b406b"
plan=json.loads(raw);jobs=[f"{i:03d}-{p}-{c}" for i,(p,c) in enumerate((p,c) for p in plan["policy"] for c in plan["virtual_initial_capital"])]
assert len(jobs)==len(set(jobs))==100
observed=[];errors=[];digest=[]
for key in jobs:
 p=root/(key+".json")
 if not p.is_file():continue
 try:
  b=p.read_bytes();x=json.loads(b);assert x["key"]==key
  assert x["status"] in ("AUDITED","FAILED")
  if x["status"]=="AUDITED":
   r=x["result"];assert r["dense_book_count"]==120804 and r["book_count"]==168 and len(r["rates"])==168 and r["orders"] and not r["denied"] and not r["rejected"]
  observed.append((key,x["status"],p.stat().st_mtime));digest.append(dict(key=key,sha256=hashlib.sha256(b).hexdigest(),status=x["status"]))
 except (AssertionError,ValueError,KeyError,TypeError):errors.append(key)
n=datetime=dt.datetime.now(dt.timezone.utc);checked=n.timestamp();last=max((x[2] for x in observed),default=None);age=checked-last if last is not None else None
complete=sum(s=="AUDITED" for _,s,_ in observed);failed=sum(s=="FAILED" for _,s,_ in observed)
if len(observed)+len(errors)==100:state="ALL_FINAL_RECORDS_OBSERVED" if not errors else "INTEGRITY_HOLD"
elif age is not None and 0<=age<=60:state="RECENT_PROGRESS_OBSERVED_NOT_PROCESS_LIVENESS_PROOF"
else:state="STALE_OR_UNKNOWN"
print(json.dumps(dict(status=state,checked_utc=n.isoformat(),planned_jobs=100,actual_audited_record_count=complete,failed_record_count=failed,invalid_record_count=len(errors),not_yet_committed=100-len(observed)-len(errors),last_final_record_age_s=round(age,3) if age is not None else None,actual_book_event_count_from_completed_records=complete*120804,verified_record_hashes=len(digest),record_index_sha256=hashlib.sha256(json.dumps(digest,sort_keys=True,separators=(",",":")).encode()).hexdigest(),raw_rows_public=0,real_orders=0,scope="Observed immutable final result files; no declaration of process liveness or prediction of finish time, not independent statistical samples or formal qualification."),sort_keys=True,indent=2))
