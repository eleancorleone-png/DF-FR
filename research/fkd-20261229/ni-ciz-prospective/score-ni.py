"""Two-arm 2027-28 NI reference score, after independent evidence review.
No network, trading, raw source parser, data fetch, or qualification.
The caller must independently verify the complete chronological acquisition journal,
all first-observed row/receipt/raw bindings and any quarantine same-byte release.
A hash verifies supplied bytes, not the truth/completeness of external review.
"""
import argparse,datetime as dt,hashlib,importlib.util,json,math,os,pathlib,re,getpass
from decimal import Decimal
from fractions import Fraction
PROTOCOL_SHA="8092a6c69e600f28ccb90ea9f8ec529bda27d2d1ecc8fdaa85f12402dcb47e2a"
KERNEL_SHA="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697"
URL="https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/ftp/Portfolios_Formed_on_NI_CSV.zip"
DATASET="CURRENT_CIZ_US_NI_SEVEN_VALUE_WEIGHTED_MONTHLY_TOTAL_RETURN"
UNIT="MONTHLY_SIMPLE_TOTAL_RETURN_DECIMAL"
COST_UNIT="BP_PER_GROSS_DRIFT_L1_INCLUDING_CASH"
ARMS={"EW6_EX_P5":[1/6]*6+[0.,0.],"EW7":[1/7]*7+[0.]}
COSTS=(0,25)
MONTHS=[202700+k for k in range(1,13)]+[202800+k for k in range(1,13)]
UTC=dt.timezone.utc
class Hold(ValueError):pass
def need(ok,reason):
 if not ok:raise Hold(reason)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def hex64(s):return type(s) is str and re.fullmatch(r"[0-9a-f]{64}",s) is not None
def strict_json(b):
 def pairs(rows):
  d={}
  for k,v in rows:need(k not in d,"DUPLICATE_JSON_KEY");d[k]=v
  return d
 return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(Hold("NONFINITE_JSON")))
def checked(b,h):
 need(type(b) is bytes and hex64(h) and sha(b)==h,"ARTIFACT_PIN");return strict_json(b)
def utc(s):
 need(type(s) is str and s.endswith("Z"),"UTC_REQUIRED")
 t=dt.datetime.fromisoformat(s[:-1]+"+00:00");need(t.tzinfo==UTC,"UTC_REQUIRED");return t
def start(m):
 y,j=divmod(m,100);return dt.datetime(y,j,1,tzinfo=UTC)
def nextmonth(m):return m+1 if m%100<12 else m+89
def load_kernel(path):
 need(path.is_file() and not path.is_symlink() and sha(path.read_bytes())==KERNEL_SHA,"KERNEL_PIN")
 spec=importlib.util.spec_from_file_location("pinned_faber_kernel",path)
 k=importlib.util.module_from_spec(spec);spec.loader.exec_module(k);return k
def validate_inputs(manifest_bytes,mh,review_bytes,rh,asof,lock_bytes,lock_sha):
 # The external independently verified pins are required, but caller
 # must prove review provenance and journal completeness outside this code.
 need(asof.tzinfo==UTC and asof>=start(202901),"BEFORE_PERIOD_END")
 m=checked(manifest_bytes,mh);r=checked(review_bytes,rh);lock=checked(lock_bytes,lock_sha)
 need(type(lock) is dict and set(lock)=={"schema","protocol_sha256","fixed_commit","actual_lock_utc","rule_only","raw_get_before_lock"} and lock["schema"]=="DF_FR_CIZ_NI_DECISION_LOCK_V1" and lock["protocol_sha256"]==PROTOCOL_SHA and type(lock["fixed_commit"]) is str and re.fullmatch(r"[0-9a-f]{40}",lock["fixed_commit"]) and lock["rule_only"] is True and lock["raw_get_before_lock"]==0 and utc(lock["actual_lock_utc"])<start(202701),"DECISION_LOCK")
 need(type(m) is dict and set(m)=={"schema","protocol_sha256","decision_lock_sha256","source_url","dataset","return_unit","cost_unit","cost_bps","primary_cost_bp","journal_sha256","rows"},"MANIFEST_FIELDS")
 need(m["schema"]=="DF_FR_NI_COMPLETE_FIRST_OUTCOME_MANIFEST_V1" and m["protocol_sha256"]==PROTOCOL_SHA and m["decision_lock_sha256"]==lock_sha and m["source_url"]==URL and m["dataset"]==DATASET and m["return_unit"]==UNIT and m["cost_unit"]==COST_UNIT and m["cost_bps"]==list(COSTS) and m["primary_cost_bp"]==25 and hex64(m["journal_sha256"]),"MANIFEST_SCOPE")
 need(type(r) is dict and set(r)=={"schema","status","manifest_sha256","protocol_sha256","decision_lock_sha256","journal_sha256","review_completed_utc","complete_ordered_journal_verified","all_first_observations_verified","reviewer_independent","ordered_row_lock_sha256","quarantine_same_raw_original_receipt_verified"},"REVIEW_FIELDS")
 need(r["schema"]=="DF_FR_NI_INDEPENDENT_FIRST_OUTCOME_REVIEW_V1" and r["status"]=="PASS_INDEPENDENT_COMPLETE_FIRST_OBSERVATIONS" and r["manifest_sha256"]==mh and r["protocol_sha256"]==PROTOCOL_SHA and r["decision_lock_sha256"]==lock_sha and r["journal_sha256"]==m["journal_sha256"] and r["complete_ordered_journal_verified"] is True and r["all_first_observations_verified"] is True and r["reviewer_independent"] is True,"INDEPENDENT_REVIEW")
 review_time=utc(r["review_completed_utc"]);need(start(202901)<=review_time<=asof,"REVIEW_TIME")
 rows=m["rows"]
 need(type(rows) is list and len(rows)==24 and [x["month"] for x in rows]==MONTHS,"COMMON_MONTHS_INCOMPLETE")
 need(r["ordered_row_lock_sha256"]==[sha(canon(x)) for x in rows],"INDEPENDENT_ROW_BINDING")
 old=None;out=[];released=[]
 for x in rows:
  need(type(x) is dict and set(x)=={"month","status","source_url","dataset","return_unit","source_sha256","source_receipt_sha256","row_sha256","first_observed_utc","quarantine_status","returns"},"ROW_FIELDS")
  need(x["status"]=="COMPLETE" and x["source_url"]==URL and x["dataset"]==DATASET and x["return_unit"]==UNIT and all(hex64(x[k]) for k in ("source_sha256","source_receipt_sha256","row_sha256")),"ROW_SCOPE_OR_UNRESOLVED")
  t=utc(x["first_observed_utc"]);slot=t.year*100+t.month
  need(202702<=slot<=202903 and t.day==27 and 0<=t.hour<16 and start(nextmonth(x["month"]))<=t<=review_time and (old is None or t>=old),"OBSERVATION_TIME_OR_ORDER")
  old=t
  need(x["quarantine_status"] in ("NOT_QUARANTINED","SAME_RAW_ORIGINAL_RECEIPT_INDEPENDENTLY_RELEASED"),"QUARANTINE_UNRESOLVED")
  if x["quarantine_status"]!="NOT_QUARANTINED":released.append({"month":x["month"],"source_sha256":x["source_sha256"],"source_receipt_sha256":x["source_receipt_sha256"],"first_observed_utc":x["first_observed_utc"],"row_lock_sha256":sha(canon(x))})
  rr=x["returns"];need(type(rr) is list and len(rr)==7,"ROW_WIDTH")
  vals=[]
  for v in rr:
   need(type(v) is str and re.fullmatch(r"[+-]?\d{1,8}(?:\.\d{1,12})?",v) is not None,"DECIMAL_RETURN_SYNTAX")
   d=Decimal(v);need(d.is_finite() and d>-1 and d not in (Decimal("-0.9999"),Decimal("-9.99")),"MISSING_OR_RETURN_DOMAIN")
   z=float(d);need(math.isfinite(z) and z>-1,"RETURN_DOMAIN");vals.append(z)
  out.append(vals)
 need(r["quarantine_same_raw_original_receipt_verified"]==released,"QUARANTINE_REVIEW_BINDING")
 return out
def score_core(kernel,returns):
 need(len(returns)==24 and all(len(r)==7 for r in returns),"COMMON_MONTHS_INCOMPLETE")
 logs={a:{c:0. for c in COSTS} for a in ARMS};grosslogs={a:0. for a in ARMS};turn={a:0. for a in ARMS};prev={a:[0.]*7+[1.] for a in ARMS}
 wealth={a:{c:1. for c in COSTS} for a in ARMS};peak={a:{c:1. for c in COSTS} for a in ARMS};dd={a:{c:0. for c in COSTS} for a in ARMS}
 for i,rr0 in enumerate(returns):
  rr=list(rr0)+[0.]
  for a,target in ARMS.items():
   old=prev[a];w=target
   gross,z,drift=kernel.step(w,old,rr,0.,False)
   need((i!=0 or math.isclose(z,2.,abs_tol=1e-12)) and gross>-1,"TURNOVER_OR_GROSS_DOMAIN")
   prev[a]=drift;turn[a]+=z;grosslogs[a]+=math.log1p(gross)
   for c in COSTS:
    net,zz,ddd=kernel.step(w,old,rr,c/10000,False)
    need(zz==z and ddd==drift and net>-1,"KERNEL_COST_PATH_INVARIANT");logs[a][c]+=math.log1p(net)
    wealth[a][c]*=1+net;peak[a][c]=max(peak[a][c],wealth[a][c]);dd[a][c]=min(dd[a][c],wealth[a][c]/peak[a][c]-1)
 low,all7=ARMS
 pairs={}
 for c in COSTS:
  net=logs[low][c]-logs[all7][c];gross=grosslogs[low]-grosslogs[all7]
  cost=net-gross
  pairs[str(c)]={"paired_net_log":net,"annualized_paired_net_log":net*12/24,"gross_log_difference":gross,"cost_log_difference":cost,"L1_difference":turn[low]-turn[all7]}
 return {"status":"COMPLETE_24_MONTHS_EXPLORATORY_NI_REFERENCE_PORTFOLIO","months":24,"cost_bps":list(COSTS),"primary_cost_bp":25,"arms":{a:{"gross_log":grosslogs[a],"net_log":logs[a],"net_wealth":wealth[a],"max_month_end_drawdown":dd[a],"modeled_cost_log":{c:logs[a][c]-grosslogs[a] for c in COSTS},"cumulative_gross_drift_L1_including_cash":turn[a]} for a in ARMS},"paired_ex_P5_minus_EW7":pairs,"qualification":"NONE","scope":"Author reference portfolio proxy and hypothetical outer costs, not tradable execution, independent market or robust alpha"}
def score_verified(kernel,mb,mh,rb,rh,asof,lb,lh):
 vals=validate_inputs(mb,mh,rb,rh,asof,lb,lh)
 return score_core(kernel,vals)
def main():
 p=argparse.ArgumentParser()
 for k in ("kernel","manifest","independent-review","decision-lock","output"):p.add_argument("--"+k,type=pathlib.Path,required=True)
 for k in ("manifest-sha256","independent-review-sha256","decision-lock-sha256","expected-user"):p.add_argument("--"+k,required=True)
 p.add_argument("--execute-approved-local",action="store_true");a=p.parse_args();os.umask(0o077)
 need(a.execute_approved_local and os.getuid()!=0 and getpass.getuser()==a.expected_user,"USER_OR_APPROVAL")
 now=dt.datetime.now(UTC);need(now>=start(202901),"BEFORE_PERIOD_END")
 need(all(x.is_file() and not x.is_symlink() for x in (a.manifest,a.independent_review,a.decision_lock)),"INPUT_PATH")
 need(a.output.parent.is_dir() and not a.output.parent.is_symlink() and a.output.parent.stat().st_mode&0o777==0o700 and not a.output.exists(),"PRIVATE_OUTPUT")
 k=load_kernel(a.kernel);mb=a.manifest.read_bytes();rb=a.independent_review.read_bytes()
 lock_sha=a.decision_lock_sha256;result=score_verified(k,mb,a.manifest_sha256,rb,a.independent_review_sha256,now,a.decision_lock.read_bytes(),lock_sha)
 result.update({"manifest_sha256":a.manifest_sha256,"independent_review_sha256":a.independent_review_sha256,"score_utc":now.isoformat(),"protocol_sha256":PROTOCOL_SHA,"decision_lock_sha256":lock_sha,"kernel_sha256":KERNEL_SHA,"real_orders":0})
 b=canon(result)
 with a.output.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 need(a.output.read_bytes()==b and a.output.stat().st_mode&0o777==0o600,"PRIVATE_OUTPUT_PIN")
 print(json.dumps({"status":result["status"],"score_sha256":sha(b),"months":24,"real_orders":0}))
if __name__=="__main__":main()
