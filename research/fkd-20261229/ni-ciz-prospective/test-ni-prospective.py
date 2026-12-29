import importlib.util,datetime as dt,json,io,zipfile,math
from pathlib import Path
from fractions import Fraction as Q
D=Path(__file__).parent
def load(name,path):
 s=importlib.util.spec_from_file_location(name,D/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
C=load("cap","capture-ni.py");S=load("score","score-ni.py");K=S.load_kernel(D/"fixed-faber-kernel.py");U=C.load_common(D/"fixed-ciz-source-r3.py")
n=0
def ok(v):
 global n
 assert v;n+=1
def hold(fn):
 try:fn()
 except ValueError:return ok(True)
 raise AssertionError("expected HOLD")
def utc(y,m,d=27,h=2):return dt.datetime(y,m,d,h,tzinfo=dt.timezone.utc)
C.protocol_check(U,(D/"protocol.json").read_bytes(),C.PROTOCOL_SHA);ok(C.timing(utc(2027,2))==202702 and C.timing(utc(2029,3))==202903)
hold(lambda:C.timing(utc(2027,1)));hold(lambda:C.timing(utc(2029,4)));hold(lambda:C.timing(utc(2028,1,26)))
def mock(rows,title=C.SECTIONS[1]):
 a=io.BytesIO();s="mock\n"+title+"\n,"+",".join(C.COLS)+"\n"+ "\n".join(rows)+"\n\nEqual Weighted Returns -- Monthly\n"
 with zipfile.ZipFile(a,"w") as z:z.writestr(C.MEMBER,s)
 return a.getvalue()
row=lambda m,values:f"{m},"+",".join(values)
raw=mock([row(202612,["INVALID"]*17),row(202701,["1"]*7+["INVALID"]*10)])
r=C.source_metadata(U,raw,utc(2027,2));ok(set(r["observations_private"])=={"202701"} and r["observations_private"]["202701"]["status"]=="COMPLETE" and r["selected_columns"]==list(range(1,8)))
hold(lambda:C.source_metadata(U,mock([row(202612,["INVALID"]*17),row(202701,["1"]*17),row(202702,["1"]*17)]),utc(2027,2)))
bad=C.source_metadata(U,mock([row(202612,["INVALID"]*17),row(202701,["-99.99"]+["1"]*16)]),utc(2027,2));ok(bad["observations_private"]["202701"]["status"]=="OBSERVED_INVALID_HOLD")
ok(C.first_observation_states([{"slot":202702,"status":"HOLD","http_status":200},{"slot":202703,"status":"PASS_LOCAL_SOURCE_METADATA_ONLY","observations_private":{"202701":{"status":"COMPLETE","row_sha256":"1"*64},"202702":{"status":"COMPLETE","row_sha256":"2"*64}}}])["202701"]["status"]=="AMBIGUOUS_SOURCE_HOLD")
terms={"schema":"DF_FR_CIZ_NI_TERMS_V1","library_url":C.LIBRARY,"source_url":C.URL,"detail_url":C.DETAIL,"html_sha256":"0"*64,"http_status":200,"checked_utc":"2027-02-27T01:00:00Z","academic_private_use":True,"no_redistribution":True,"source_link_verified":True,"ciz_current_total_return_verified":True,"ni_groups_verified":True,"unit_percent_verified":False};b=json.dumps(terms).encode();rec={}
hold(lambda:C.qualify_received(U,b"NOT_ARCHIVE",utc(2027,2),202702,b,C.sha(b),rec));ok(rec["unit_status"]=="UNVERIFIED_RAW_QUARANTINE")
# Actual economic core synthetic vs independent Fraction arithmetic, new monthly weights and cash entry.
returns=[[Q(1,100),Q(-1,100),Q(2,100),Q(0),Q(1,50),Q(-1,50),Q(-i%4,100)] for i in range(24)]
out=S.score_core(K,[[float(v) for v in rr] for rr in returns]);maxdiff=0
for name,w in [("EW6_EX_P5",[Q(1,6)]*6+[Q(0)]*2),("EW7",[Q(1,7)]*7+[Q(0)])]:
 old=[Q(0)]*7+[Q(1)];t=Q(0);wealth={0:Q(1),25:Q(1)}
 for rr in returns:
  r=rr+[Q(0)];gross=sum(a*b for a,b in zip(w,r));z=sum(abs(a-b) for a,b in zip(w,old));t+=z
  for bp in wealth:wealth[bp]*=(1-Q(bp,10000)*z)*(1+gross)
  old=[a*(1+b)/(1+gross) for a,b in zip(w,r)]
 for bp in wealth:
  err=abs(out["arms"][name]["net_log"][bp]-math.log(float(wealth[bp])));maxdiff=max(maxdiff,err);ok(err<1e-12)
 ok(abs(out["arms"][name]["cumulative_gross_drift_L1_including_cash"]-float(t))<1e-12)
ok(out["months"]==24 and abs(out["paired_ex_P5_minus_EW7"]["25"]["annualized_paired_net_log"]-out["paired_ex_P5_minus_EW7"]["25"]["paired_net_log"]/2)<1e-15)
hold(lambda:S.score_core(K,[[0.]*7]*23));hold(lambda:S.validate_inputs(b"", "", b"", "", utc(2028,12),b"",""))
print(json.dumps({"new_target_capture_and_score_controls":n,"fraction_max_abs_error":maxdiff,"market_GETs":0,"real_rows":0,"schedule_created":False,"actual_score_calls":0}))

# New 24-label cross-year manifest/decision binding, not old 12mo tests.
lb=S.canon({"schema":"DF_FR_CIZ_NI_DECISION_LOCK_V1","protocol_sha256":S.PROTOCOL_SHA,"fixed_commit":"f"*40,"actual_lock_utc":"2026-12-29T06:45:00Z","rule_only":True,"raw_get_before_lock":0});lh=S.sha(lb)
rows=[]
for m in S.MONTHS:
 q=S.nextmonth(m);rows.append({"month":m,"status":"COMPLETE","source_url":S.URL,"dataset":S.DATASET,"return_unit":S.UNIT,"source_sha256":"1"*64,"source_receipt_sha256":"2"*64,"row_sha256":"3"*64,"first_observed_utc":f"{q//100}-{q%100:02}-27T02:00:00Z","quarantine_status":"NOT_QUARANTINED","returns":["0"]*7})
m={"schema":"DF_FR_NI_COMPLETE_FIRST_OUTCOME_MANIFEST_V1","protocol_sha256":S.PROTOCOL_SHA,"decision_lock_sha256":lh,"source_url":S.URL,"dataset":S.DATASET,"return_unit":S.UNIT,"cost_unit":S.COST_UNIT,"cost_bps":list(S.COSTS),"primary_cost_bp":25,"journal_sha256":"4"*64,"rows":rows}
def check(man):
 mb=S.canon(man);mh=S.sha(mb)
 rev={"schema":"DF_FR_NI_INDEPENDENT_FIRST_OUTCOME_REVIEW_V1","status":"PASS_INDEPENDENT_COMPLETE_FIRST_OBSERVATIONS","manifest_sha256":mh,"protocol_sha256":S.PROTOCOL_SHA,"decision_lock_sha256":lh,"journal_sha256":man["journal_sha256"],"review_completed_utc":"2029-03-27T03:00:00Z","complete_ordered_journal_verified":True,"all_first_observations_verified":True,"reviewer_independent":True,"ordered_row_lock_sha256":[S.sha(S.canon(x)) for x in man["rows"]],"quarantine_same_raw_original_receipt_verified":[]}
 rb=S.canon(rev);return S.validate_inputs(mb,mh,rb,S.sha(rb),utc(2029,3,27,4),lb,lh)
ok(len(check(m))==24);hold(lambda:check({**m,"rows":rows[:-1]}))
hold(lambda:check({**m,"rows":[{**rows[0],"first_observed_utc":"2027-01-27T02:00:00Z"}]+rows[1:]}))
print(json.dumps({"total_new_controls":n,"fraction_max_abs_error":maxdiff,"market_GETs":0,"real_rows":0,"schedule_created":False}))
