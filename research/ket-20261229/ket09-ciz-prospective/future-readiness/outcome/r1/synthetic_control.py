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
p1=fixture_target(202701)
t1=target_packet(*p1,None,synthetic=True)
prior={k:t1[k] for k in ("month","lock_sha256","receipt_sha256")}
p2=fixture_target(202702,prior)
t2=target_packet(*p2,prior,synthetic=True)
old=acq("2027-01-27T00:00:00Z",202612,["202612,UNREAD"])
a1=acq("2027-02-27T00:00:00Z",202701,["202701,10,1,2,3,4,5,6,7,8,9","202702,UNREAD"])
a2=acq("2027-03-27T00:00:00Z",202702,["202701,99,99,99,99,99,99,99,99,99,99","202702,-5,1,2,3,4,5,6,7,8,9","202703,UNREAD"])
acquisitions=[old,a1,a2]
asof="2027-03-28T00:00:00Z"
o1,m1=first_outcome(t1,acquisitions,asof)
o2,m2=first_outcome(t2,acquisitions,asof)
ck("first_received_not_revision",o1["returns"][0]==.1 and m1["later_receipts_not_scored"]==[a2[1]])
ck("second_and_later_not_parsed",o2["returns"][0]==-.05)
ck("outcome_target_pin",o1["target_lock_sha256"]==p1[2] and o1["target_receipt_sha256"]==p1[4])
ck("prior_lock_exact",first_outcome(t1,acquisitions,asof,prior=o1)[0]==o1)
refuse("refuse_prior_replacement",lambda:first_outcome(t1,[a2],asof,prior=o1),"FIRST_OUTCOME_REPLACEMENT_REFUSED")
refuse("not_ended",lambda:first_outcome(t2,[a1],"2027-02-28T12:00:00Z"),"OUTCOME_NOT_ENDED")
refuse("unreceived_future",lambda:first_outcome(t1,acquisitions,"2027-03-01T00:00:00Z"),"ACQUISITION_ORDER_OR_FUTURE")
refuse("missing_month_no_retry",lambda:first_outcome(t1,[acq("2027-02-20T00:00:00Z",202701,["202701,-99.99,1,2,3,4,5,6,7,8,9"]),a2],asof),"OUTCOME_MISSING_OR_DOMAIN")
refuse("before_month_end",lambda:first_outcome(t1,[acq("2027-01-30T00:00:00Z",202701,["202701,1,1,1,1,1,1,1,1,1,1"])],asof),"OUTCOME_BEFORE_END")
refuse("metadata_says_but_row_missing",lambda:first_outcome(t1,[acq("2027-02-20T00:00:00Z",202701,["202612,UNREAD"])],asof),"OUTCOME_MONTH_MISSING")
refuse("reordered_receipts",lambda:first_outcome(t1,[a2,a1],asof),"ACQUISITION_ORDER_OR_FUTURE")
refuse("corrupt_raw",lambda:first_outcome(t1,[(a1[0],a1[1],b"wrong")],asof),"OUTCOME_SOURCE_PIN")
out=[(canon(o),sha(canon(o))) for o in (o1,o2)]
s=_score_packets([p1,p2],out,True)
ck("two_month_prefix",s["status"]=="CONTIGUOUS_PREFIX_DESCRIPTIVE_ONLY" and s["months"]==2 and s["qualification"]=="NONE")
# independent rational cross-check of strict and hold path, no actual market values.
for arm in ARMS:
 old=[Fraction(0)]*10;wealth=Fraction(1);ts=Fraction(0)
 for i,(target,o) in enumerate(zip((t1,t2),(o1,o2))):
  w=[Fraction(x) for x in target["weights"][arm]]
  rr=[Fraction(str(x)) for x in o["returns"]]
  turn=Fraction(1) if i==0 else sum(abs(x-y) for x,y in zip(w,old))
  gross=sum(x*y for x,y in zip(w,rr))
  wealth*= (1-Fraction(25,10000)*turn)*(1+gross)
  old=[x*(1+r)/(1+gross) for x,r in zip(w,rr)]
  ts+=turn
 ck("wealth_L1_"+arm,abs(s["arms"][arm]["wealth"][25]-float(wealth))<1e-12 and abs(s["arms"][arm]["L1"]-float(ts))<1e-12)
ck("initial_first_not_reset",s["arms"]["K_hold5"]["L1"]!=2)
ck("cost_decomposition",all(abs(y["net_log"]-y["gross_log"]-y["fee_log"])<1e-12 for x in s["paired"].values() for y in x.values()))
refuse("gap_no_reset",lambda:_score_packets([p2],[out[1]],True),"TARGET_CHAIN")
refuse("missing_outcome",lambda:_score_packets([p1,p2],[out[0]],True),"PREFIX_COUNT")
rb=strict_json(a1[0]);del rb["prior_terms_html_sha256"];bb=canon(rb)
refuse("terms_receipt_missing",lambda:first_outcome(t1,[(bb,sha(bb),a1[2])],asof),"TERMS_RECEIPT_MISSING")
bad=copy.deepcopy(o2);bad["target_lock_sha256"]="0"*64
refuse("wrong_outcome_target",lambda:_score_packets([p1,p2],[out[0],(canon(bad),sha(canon(bad)))],True),"OUTCOME_TIME_OR_TARGET_BINDING")
l=strict_json(p2[1]);r=strict_json(p2[3]);l["previous_lock"]["lock_sha256"]="0"*64;r["previous_lock"]=l["previous_lock"];r["target_lock_sha256"]=sha(canon(l));r["private_lock_bytes"]=len(canon(l))
refuse("wrong_chain",lambda:target_packet(202702,canon(l),sha(canon(l)),canon(r),sha(canon(r)),prior,True),"TARGET_CHAIN")
r=strict_json(p2[3]);r["actual_lock_finished_utc"]="2027-02-01T00:00:00Z"
refuse("late_target",lambda:target_packet(202702,p2[1],p2[2],canon(r),sha(canon(r)),prior,True),"TARGET_TIME")
refuse("actual_Jan_anchor_not_synthetic",lambda:target_packet(*p1,None,synthetic=False),"JAN_ACTUAL_ANCHOR")
print(json.dumps({"status":"PASS_SYNTHETIC_OUTCOME_LOCK_AND_PREFIX_CONTRACT_ONLY","checks":checks,"count":len(checks),"actual_target_reads":0,"actual_source_reads":0,"new_gets":0,"real_score_calls":0,"full_year_scoring":"NOT_RUN","physical_installation":"NOT_RUN"},sort_keys=True))
