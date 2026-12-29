"""Two-arm 2027 investment reference score, after independent evidence review.
No network, trading, raw source parser, data fetch, or qualification.
The caller must independently verify the complete chronological acquisition journal,
all first-observed row/receipt/raw bindings and any quarantine same-byte release.
A hash verifies supplied bytes, not the truth/completeness of external review.
"""
import argparse,datetime as dt,hashlib,importlib.util,json,math,os,pathlib,re,getpass
from decimal import Decimal
from fractions import Fraction
PROTOCOL_SHA="8584b3f2a8112ee7618540002360d032f13f0973f9fd7610429d3b718b99d856"
LOCK_SHA="94c263f78e0b5fcda39526edc028f34d29d57d606d8a46ada36c4d558ef15b60"
KERNEL_SHA="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697"
URL="https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/ftp/6_Portfolios_ME_INV_2x3_CSV.zip"
DATASET="CURRENT_CIZ_US_SIZE_INVESTMENT_2X3_VALUE_WEIGHTED_MONTHLY_TOTAL_RETURN"
UNIT="MONTHLY_SIMPLE_TOTAL_RETURN_DECIMAL"
COST_UNIT="BP_PER_RISK_SLEEVE_DRIFT_L1_FIRST_ENTRY_ONE"
ARMS={"LOW_INV_LONG_ONLY":[.5,0.,0.,.5,0.,0.],"MID_INV_LONG_ONLY":[0.,.5,0.,0.,.5,0.]}
COSTS=(0,10,25,50)
MONTHS=list(range(202701,202713))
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
def validate_inputs(manifest_bytes,mh,review_bytes,rh,asof):
 # The external independently verified pins are required, but caller
 # must prove review provenance and journal completeness outside this code.
 need(asof.tzinfo==UTC and asof>=start(202801),"BEFORE_PERIOD_END")
 m=checked(manifest_bytes,mh);r=checked(review_bytes,rh)
 need(type(m) is dict and set(m)=={"schema","protocol_sha256","decision_lock_sha256","source_url","dataset","return_unit","cost_unit","cost_bps","primary_cost_bp","journal_sha256","rows"},"MANIFEST_FIELDS")
 need(m["schema"]=="DF_FR_INVESTMENT_COMPLETE_FIRST_OUTCOME_MANIFEST_V1" and m["protocol_sha256"]==PROTOCOL_SHA and m["decision_lock_sha256"]==LOCK_SHA and m["source_url"]==URL and m["dataset"]==DATASET and m["return_unit"]==UNIT and m["cost_unit"]==COST_UNIT and m["cost_bps"]==list(COSTS) and m["primary_cost_bp"]==25 and hex64(m["journal_sha256"]),"MANIFEST_SCOPE")
 need(type(r) is dict and set(r)=={"schema","status","manifest_sha256","protocol_sha256","decision_lock_sha256","journal_sha256","review_completed_utc","complete_ordered_journal_verified","all_first_observations_verified","reviewer_independent","ordered_row_lock_sha256","quarantine_same_raw_original_receipt_verified"},"REVIEW_FIELDS")
 need(r["schema"]=="DF_FR_INVESTMENT_INDEPENDENT_FIRST_OUTCOME_REVIEW_V1" and r["status"]=="PASS_INDEPENDENT_COMPLETE_FIRST_OBSERVATIONS" and r["manifest_sha256"]==mh and r["protocol_sha256"]==PROTOCOL_SHA and r["decision_lock_sha256"]==LOCK_SHA and r["journal_sha256"]==m["journal_sha256"] and r["complete_ordered_journal_verified"] is True and r["all_first_observations_verified"] is True and r["reviewer_independent"] is True,"INDEPENDENT_REVIEW")
 review_time=utc(r["review_completed_utc"]);need(start(202801)<=review_time<=asof,"REVIEW_TIME")
 rows=m["rows"]
 need(type(rows) is list and len(rows)==12 and [x["month"] for x in rows]==MONTHS,"COMMON_MONTHS_INCOMPLETE")
 need(r["ordered_row_lock_sha256"]==[sha(canon(x)) for x in rows],"INDEPENDENT_ROW_BINDING")
 old=None;out=[];released=[]
 for x in rows:
  need(type(x) is dict and set(x)=={"month","status","source_url","dataset","return_unit","source_sha256","source_receipt_sha256","row_sha256","first_observed_utc","quarantine_status","returns"},"ROW_FIELDS")
  need(x["status"]=="COMPLETE" and x["source_url"]==URL and x["dataset"]==DATASET and x["return_unit"]==UNIT and all(hex64(x[k]) for k in ("source_sha256","source_receipt_sha256","row_sha256")),"ROW_SCOPE_OR_UNRESOLVED")
  t=utc(x["first_observed_utc"]);slot=t.year*100+t.month
  need(202702<=slot<=202803 and t.day==27 and 0<=t.hour<16 and start(nextmonth(x["month"]))<=t<=review_time and (old is None or t>=old),"OBSERVATION_TIME_OR_ORDER")
  old=t
  need(x["quarantine_status"] in ("NOT_QUARANTINED","SAME_RAW_ORIGINAL_RECEIPT_INDEPENDENTLY_RELEASED"),"QUARANTINE_UNRESOLVED")
  if x["quarantine_status"]!="NOT_QUARANTINED":released.append({"month":x["month"],"source_sha256":x["source_sha256"],"source_receipt_sha256":x["source_receipt_sha256"],"first_observed_utc":x["first_observed_utc"],"row_lock_sha256":sha(canon(x))})
  rr=x["returns"];need(type(rr) is list and len(rr)==6,"ROW_WIDTH")
  vals=[]
  for v in rr:
   need(type(v) is str and re.fullmatch(r"[+-]?\d{1,8}(?:\.\d{1,12})?",v) is not None,"DECIMAL_RETURN_SYNTAX")
   d=Decimal(v);need(d.is_finite() and d>-1 and d not in (Decimal("-0.9999"),Decimal("-9.99")),"MISSING_OR_RETURN_DOMAIN")
   z=float(d);need(math.isfinite(z) and z>-1,"RETURN_DOMAIN");vals.append(z)
  out.append(vals)
 need(r["quarantine_same_raw_original_receipt_verified"]==released,"QUARANTINE_REVIEW_BINDING")
 return out
def score_core(kernel,returns):
 need(len(returns)==12,"COMMON_MONTHS_INCOMPLETE")
 logs={a:{c:0. for c in COSTS} for a in ARMS};grosslogs={a:0. for a in ARMS};turn={a:0. for a in ARMS};prev={a:[0.]*6 for a in ARMS}
 for i,rr in enumerate(returns):
  for a,target in ARMS.items():
   old=prev[a];w=target if i in (0,6) else old
   gross,z,drift=kernel.step(w,old,rr,0.,i==0)
   need((i!=0 or z==1.) and (i in (0,6) or z==0.) and gross>-1,"TURNOVER_OR_GROSS_DOMAIN")
   prev[a]=drift;turn[a]+=z;grosslogs[a]+=math.log1p(gross)
   for c in COSTS:
    net,zz,dd=kernel.step(w,old,rr,c/10000,i==0)
    need(zz==z and dd==drift and net>-1,"KERNEL_COST_PATH_INVARIANT");logs[a][c]+=math.log1p(net)
 low,mid=ARMS
 pairs={}
 for c in COSTS:
  net=logs[low][c]-logs[mid][c];gross=grosslogs[low]-grosslogs[mid]
  cost=net-gross
  pairs[str(c)]={"paired_net_log":net,"gross_log_difference":gross,"cost_log_difference":cost,"L1_difference":turn[low]-turn[mid]}
 return {"status":"COMPLETE_12_MONTHS_EXPLORATORY_REFERENCE_PORTFOLIO","months":12,"cost_bps":list(COSTS),"primary_cost_bp":25,"materiality_descriptive_log_units":.005,"arms":{a:{"gross_log":grosslogs[a],"net_log":logs[a],"modeled_cost_log":{c:logs[a][c]-grosslogs[a] for c in COSTS},"cumulative_risk_sleeve_L1":turn[a]} for a in ARMS},"paired_low_minus_mid":pairs,"qualification":"NONE","scope":"Author reference portfolio proxy and hypothetical outer costs, not tradable execution or robust alpha"}
def score_verified(kernel,mb,mh,rb,rh,asof):
 vals=validate_inputs(mb,mh,rb,rh,asof)
 return score_core(kernel,vals)
def main():
 p=argparse.ArgumentParser()
 for k in ("kernel","manifest","independent-review","output"):p.add_argument("--"+k,type=pathlib.Path,required=True)
 for k in ("manifest-sha256","independent-review-sha256","expected-user"):p.add_argument("--"+k,required=True)
 p.add_argument("--execute-approved-local",action="store_true");a=p.parse_args();os.umask(0o077)
 need(a.execute_approved_local and os.getuid()!=0 and getpass.getuser()==a.expected_user,"USER_OR_APPROVAL")
 now=dt.datetime.now(UTC);need(now>=start(202801),"BEFORE_PERIOD_END")
 need(all(x.is_file() and not x.is_symlink() for x in (a.manifest,a.independent_review)),"INPUT_PATH")
 need(a.output.parent.is_dir() and not a.output.parent.is_symlink() and a.output.parent.stat().st_mode&0o777==0o700 and not a.output.exists(),"PRIVATE_OUTPUT")
 k=load_kernel(a.kernel);mb=a.manifest.read_bytes();rb=a.independent_review.read_bytes()
 result=score_verified(k,mb,a.manifest_sha256,rb,a.independent_review_sha256,now)
 result.update({"manifest_sha256":a.manifest_sha256,"independent_review_sha256":a.independent_review_sha256,"score_utc":now.isoformat(),"protocol_sha256":PROTOCOL_SHA,"decision_lock_sha256":LOCK_SHA,"kernel_sha256":KERNEL_SHA,"real_orders":0})
 b=canon(result)
 with a.output.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 need(a.output.read_bytes()==b and a.output.stat().st_mode&0o777==0o600,"PRIVATE_OUTPUT_PIN")
 print(json.dumps({"status":result["status"],"score_sha256":sha(b),"months":12,"real_orders":0}))
if __name__=="__main__":main()
