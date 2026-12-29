"""Synthetic-only paired score controls and independent exact-fraction oracle."""
import argparse,copy,datetime as dt,importlib.util,json,math,pathlib,os
from fractions import Fraction as Q
p=argparse.ArgumentParser();p.add_argument("--root",required=True,type=pathlib.Path);a=p.parse_args();root=a.root
spec=importlib.util.spec_from_file_location("investment_score",root/"score-investment.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
k=m.load_kernel(root/"fixed-faber-kernel.py");checks=[]
def ck(k,v):assert v,k;checks.append(k)
def refuse(k,f):
 try:f()
 except (ValueError,TypeError,KeyError):checks.append(k);return
 raise AssertionError(k)
asof=dt.datetime(2028,3,27,12,tzinfo=dt.timezone.utc)
rows=[]
for i,month in enumerate(m.MONTHS):
 n=m.nextmonth(month);y,j=divmod(n,100)
 rr=["0.10","-0.02","0","-0.01","0.03","0"] if i%2==0 else ["-0.04","0.01","0","0.05","-0.02","0"]
 rows.append({"month":month,"status":"COMPLETE","source_url":m.URL,"dataset":m.DATASET,"return_unit":m.UNIT,"source_sha256":m.sha(f"synthetic-raw-{i}".encode()),"source_receipt_sha256":m.sha(f"synthetic-receipt-{i}".encode()),"row_sha256":m.sha(f"synthetic-row-{i}".encode()),"first_observed_utc":f"{y}-{j:02}-27T02:00:00Z","quarantine_status":"NOT_QUARANTINED","returns":rr})
base={"schema":"DF_FR_INVESTMENT_COMPLETE_FIRST_OUTCOME_MANIFEST_V1","protocol_sha256":m.PROTOCOL_SHA,"decision_lock_sha256":m.LOCK_SHA,"source_url":m.URL,"dataset":m.DATASET,"return_unit":m.UNIT,"cost_unit":m.COST_UNIT,"cost_bps":list(m.COSTS),"primary_cost_bp":25,"journal_sha256":"a"*64,"rows":rows}
def packets(x,changes=None):
 b=m.canon(x);h=m.sha(b)
 r={"schema":"DF_FR_INVESTMENT_INDEPENDENT_FIRST_OUTCOME_REVIEW_V1","status":"PASS_INDEPENDENT_COMPLETE_FIRST_OBSERVATIONS","manifest_sha256":h,"protocol_sha256":m.PROTOCOL_SHA,"decision_lock_sha256":m.LOCK_SHA,"journal_sha256":x["journal_sha256"],"review_completed_utc":"2028-03-27T11:00:00Z","complete_ordered_journal_verified":True,"all_first_observations_verified":True,"reviewer_independent":True,"ordered_row_lock_sha256":[m.sha(m.canon(z)) for z in x["rows"]],"quarantine_same_raw_original_receipt_verified":[{"month":z["month"],"source_sha256":z["source_sha256"],"source_receipt_sha256":z["source_receipt_sha256"],"first_observed_utc":z["first_observed_utc"],"row_lock_sha256":m.sha(m.canon(z))} for z in x["rows"] if z["quarantine_status"]=="SAME_RAW_ORIGINAL_RECEIPT_INDEPENDENTLY_RELEASED"]}
 if changes:r.update(changes)
 rb=m.canon(r);return b,h,rb,m.sha(rb)
def score(x=base,changes=None,t=asof):return m.score_verified(k,*packets(x,changes),t)
result=score();ck("FULL_YEAR_ONLY",result["months"]==12 and result["qualification"]=="NONE")
# Independent Fraction oracle: derive wealth, drift and turnover from exact
# rational returns, not original kernel; logs only at full-year output.
oracle={};maxerr=0.
for arm,w0 in {"LOW_INV_LONG_ONLY":[Q(1,2),Q(0),Q(0),Q(1,2),Q(0),Q(0)],"MID_INV_LONG_ONLY":[Q(0),Q(1,2),Q(0),Q(0),Q(1,2),Q(0)]}.items():
 wealth={c:Q(1) for c in m.COSTS};grosswealth=Q(1);turn=Q(0);prev=[Q(0)]*6
 for i,row in enumerate(rows):
  rr=list(map(Q,row["returns"]));w=w0 if i in (0,6) else prev
  T=Q(1) if i==0 else sum(abs(x-y) for x,y in zip(w,prev))
  assert i in (0,6) or T==0
  g=sum(a*b for a,b in zip(w,rr));grosswealth*=1+g
  prev=[w[i]*(1+rr[i])/(1+g) for i in range(6)]
  for c in m.COSTS:wealth[c]*=(1-Q(c,10000)*T)*(1+g)
  turn+=T
 logs={str(c):math.log(float(wealth[c])) for c in m.COSTS};gross=math.log(float(grosswealth))
 oracle[arm]={"logs":logs,"gross":gross,"turn":float(turn)}
 z=result["arms"][arm]
 diffs=[abs(z["gross_log"]-gross),abs(z["cumulative_risk_sleeve_L1"]-float(turn))]
 for c in m.COSTS:diffs.extend([abs(z["net_log"][c]-logs[str(c)]),abs(z["modeled_cost_log"][c]-(logs[str(c)]-gross))])
 maxerr=max(maxerr,*diffs);ck("FRACTION_ORACLE_"+arm,max(diffs)<1e-12)
low,mid=oracle.values()
for cost in m.COSTS:
 p=result["paired_low_minus_mid"][str(cost)];net=low["logs"][str(cost)]-mid["logs"][str(cost)];gross=low["gross"]-mid["gross"]
 err=max(abs(p["paired_net_log"]-net),abs(p["gross_log_difference"]-gross),abs(p["cost_log_difference"]-(net-gross)),abs(p["L1_difference"]-(low["turn"]-mid["turn"])))
 maxerr=max(maxerr,err);ck("PAIRED_DECOMPOSITION_"+str(cost),err<1e-12)
ck("PRIMARY_25BP_FIXED",result["primary_cost_bp"]==25 and result["materiality_descriptive_log_units"]==.005)
def change_row(i,key,value):
 x=copy.deepcopy(base);x["rows"][i][key]=value;return x
for key,val in [("status","UNKNOWN"),("status","OBSERVED_INVALID_HOLD"),("source_url","https://invalid.example"),("return_unit","PERCENT"),("dataset","OTHER"),("first_observed_utc","2027-01-27T02:00:00Z"),("quarantine_status","UNVERIFIED_RAW_QUARANTINE"),("returns",["-0.9999"]*6),("returns",["0"]*5)]:
 x=change_row(0,key,val);refuse("ROW_REFUSE_"+key+"_"+str(val),lambda x=x:score(x))
x=copy.deepcopy(base);x["rows"].pop(3);refuse("MISSING_MONTH",lambda:score(x))
x=copy.deepcopy(base);x["rows"][4]=x["rows"][3];refuse("DUPLICATE_MONTH",lambda:score(x))
for field,value in [("primary_cost_bp",10),("cost_bps",[0,5,25,50]),("cost_unit","OTHER"),("protocol_sha256","b"*64)]:
 x={**base,field:value};refuse("MANIFEST_REFUSE_"+field,lambda x=x:score(x))
for field,val in [("complete_ordered_journal_verified",False),("all_first_observations_verified",False),("reviewer_independent",False),("manifest_sha256","b"*64),("ordered_row_lock_sha256",[]),("review_completed_utc","2027-12-27T02:00:00Z")]:
 refuse("REVIEW_REFUSE_"+field,lambda field=field,val=val:score(base,{field:val}))
refuse("SCORE_TOO_EARLY",lambda:score(t=dt.datetime(2027,12,31,23,59,tzinfo=dt.timezone.utc)))
refuse("NO_REVIEW_BYTES",lambda:m.score_verified(k,*packets(base)[:2],b"{}",m.sha(b"{}"),asof))
x=change_row(0,"quarantine_status","SAME_RAW_ORIGINAL_RECEIPT_INDEPENDENTLY_RELEASED")
refuse("SAME_RAW_REVIEW_ABSENT",lambda:score(x,{"quarantine_same_raw_original_receipt_verified":[]}))
ck("SYNTHETIC_SAME_RAW_RELEASE_REVIEW_BINDING",score(x)["months"]==12)
result={"status":"PASS_SYNTHETIC_TWO_ARM_PERIOD_END_SCORE_PREPARATION_ONLY","checks":checks,"check_count":len(checks),"independent_fraction_max_absolute_difference":maxerr,"score_code_sha256":m.sha((root/"score-investment.py").read_bytes()),"kernel_sha256":m.KERNEL_SHA,"actual_source_GET":0,"actual_financial_scores":0,"scope":"Fully synthetic returns only. External journal and independent review envelope provenance must be established outside scorer, not self-attestation. No raw source or actual outcomes read; no public per-month values."}
os.umask(0o077);raw=m.canon(result)
with (root/"score-investment-synthetic-receipt.json").open("xb") as f:f.write(raw)
print(json.dumps({**result,"receipt_sha256":m.sha(raw)}))
