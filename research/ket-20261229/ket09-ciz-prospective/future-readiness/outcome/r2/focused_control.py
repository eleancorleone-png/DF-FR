import copy
def fixture_target(m,prev=None):
 schema="DF_FR_KET09_JAN_TARGET_LOCK_V1" if prev is None else "DF_FR_KET09_MONTH_TARGET_LOCK_V2"
 b=start(m)-dt.timedelta(days=3);e=b+dt.timedelta(seconds=1)
 c=JAN_COMPILER if prev is None else NEXT_COMPILER
 src={"url":URL,"dataset":DATASET,"actual_acquisition_utc":(b-dt.timedelta(days=1)).isoformat()}
 def w(i):return ["1/3" if j in i else "0/1" for j in range(10)]
 weights={"K_strict":w([0,1,2]),"K_hold5":w([0,1,2]),"N_strict":w([3,4,5]),"N_hold5":w([3,4,5]),"EW":["1/10"]*10}
 if prev:
  weights["K_strict"]=w([1,2,6]);weights["N_strict"]=w([4,5,8])
 l={"schema":schema,"target_month":m,"protocol_commit":PROTOCOL_COMMIT,"protocol_blob":PROTOCOL_BLOB,"protocol_sha256":PROTOCOL_SHA,"kernel_sha256":KERNEL_SHA,"compiler_sha256":c,
    "source":src,"target_lock_started_utc":b.isoformat(),"deadline_utc":start(m).isoformat(),"feature_cutoff":shift(m,-3),"score_sentinel_observation_label":shift(m,-2),
    "feature_months":[shift(m,j) for j in range(-14,-2)],"targets":{"target_weights":weights},"decision_eligible":False,"real_execution_authorized":False}
 if prev:l["previous_lock"]=prev
 r={k:l[k] for k in ("target_month","protocol_commit","protocol_blob","protocol_sha256","kernel_sha256","compiler_sha256","source","deadline_utc","feature_cutoff","score_sentinel_observation_label")}
 r.update(status="LOCKED_JAN2027_EXPLORATORY_TARGETS_ONLY" if prev is None else "LOCKED_MONTH2027_EXPLORATORY_TARGETS_ONLY",actual_lock_started_utc=b.isoformat(),actual_lock_finished_utc=e.isoformat(),outcome_reads=0,economic_runs=0,real_orders=0,target_lock_sha256=sha(canon(l)),private_lock_bytes=len(canon(l)))
 if prev:r["previous_lock"]=prev
 return (m,canon(l),sha(canon(l)),canon(r),sha(canon(r)))
def acq(stamp,latest,rows):
 b=io.BytesIO()
 with zipfile.ZipFile(b,"w",compression=zipfile.ZIP_DEFLATED) as z:
  z.writestr("fixture.csv","Average Value Weighted Returns -- Monthly\n,"+",".join(NAMES)+"\n"+"\n".join(rows)+"\n")
 raw=b.getvalue()
 r={"received_utc":stamp,"status":"PASS_LOCAL_SOURCE_METADATA_ONLY","attempted":1,"http_status":200,"url":URL,"protocol_sha256":PROTOCOL_SHA,"protocol_commit":PROTOCOL_COMMIT,"protocol_blob":PROTOCOL_BLOB,
 "ciz_identity":"OFFICIAL_CURRENT_AUTHOR_URL_AND_2025_RELEASE_DECLARATION","section":"Average Value Weighted Returns -- Monthly","columns":NAMES,"bytes":len(raw),"raw_sha256":sha(raw),"latest_month":latest,"prior_terms_html_sha256":"1"*64}
 rb=canon(r);return rb,sha(rb),raw
checks={}
def ck(k,v):
 assert v,k
 checks[k]=True
def refuse(k,fn,reason):
 try:fn()
 except (Hold,ValueError,ArithmeticError,KeyError) as e:ck(k,str(e)==reason)
 else:raise AssertionError(k)
p1=fixture_target(202701);t1=target_packet(*p1,None,synthetic=True)
prior={k:t1[k] for k in ("month","lock_sha256","receipt_sha256")}
p2=fixture_target(202702,prior);t2=target_packet(*p2,prior,synthetic=True)
ck("new_exact_future_compiler_accepted",t2["month"]==202702)
l=strict_json(p2[1]);r=strict_json(p2[3]);l["compiler_sha256"]=r["compiler_sha256"]="388c45d1f705f472cf20262597b03525ae8f89951183ad49e28f3f18a67539c3"
lb=canon(l);r["target_lock_sha256"]=sha(lb);r["private_lock_bytes"]=len(lb);rb=canon(r)
refuse("old_future_compiler_refused",lambda:target_packet(202702,lb,sha(lb),rb,sha(rb),prior,True),"TARGET_COMPILER_PIN")
a=acq("2027-02-27T00:00:00Z",202701,["202701,1,1,1,1,1,1,1,1,1,1"])
r=strict_json(a[0]);r["fixed_feature_window_available_labels"]=False;r["final_cohort_coverage_complete"]=False
rb=canon(r)
o,meta=first_outcome(t1,[(rb,sha(rb),a[2])],"2027-02-28T00:00:00Z")
ck("partial_coverage_receipt_earlier_outcome_accepted",o["target_month"]==202701 and o["source_receipt_sha256"]==sha(rb))
print(json.dumps({"status":"PASS_FOCUSED_SYNTHETIC_COMPILER_PIN_AND_PARTIAL_RECEIPT","checks":checks,"count":len(checks),"actual_source_reads":0,"actual_target_reads":0,"economic_calls":0,"full_r1_rerun":False},sort_keys=True))
