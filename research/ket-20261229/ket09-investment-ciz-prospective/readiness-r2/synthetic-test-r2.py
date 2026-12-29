"""Synthetic-only validation, no real source GET, no worker or scoring."""
import argparse,datetime as dt,hashlib,importlib.util,io,json,pathlib,zipfile
from email.message import Message
from unittest.mock import Mock
p=argparse.ArgumentParser()
for k in ("root","protocol"):p.add_argument("--"+k,type=pathlib.Path,required=True)
a=p.parse_args();root=a.root
s=importlib.util.spec_from_file_location("investment_capture",root/"capture-investment-r2.py");m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
c=m.load_common(root/"fixed-ciz-source-r3.py")
checks=[]
def ck(k,v):
 assert v,k;checks.append(k)
def refuse(k,f):
 try:f()
 except (ValueError,TypeError,KeyError,zipfile.BadZipFile,UnicodeError):checks.append(k);return
 raise AssertionError(k)
t=dt.datetime(2027,2,27,2,tzinfo=dt.timezone.utc)
prot=a.protocol.read_bytes();m.protocol_check(c,prot,m.PROTOCOL_SHA);ck("EXACT_REVIEWED_PROTOCOL",True)
refuse("ALTERED_PROTOCOL_REFUSED",lambda:m.protocol_check(c,prot+b" ",m.PROTOCOL_SHA))
lock={"schema":"DF_FR_CIZ_SIZE_INVESTMENT_DECISION_LOCK_V1","protocol_sha256":m.PROTOCOL_SHA,"fixed_commit":"a"*40,"actual_lock_utc":"2026-12-29T03:00:00Z","rule_only":True,"raw_get_before_lock":0}
b=json.dumps(lock).encode();m.decision_lock_check(c,b,m.sha(b));ck("SYNTHETIC_PRE_DEADLINE_LOCK",True)
for key,value in [("actual_lock_utc","2027-01-01T00:00:00Z"),("raw_get_before_lock",1),("protocol_sha256","a"*64)]:
 q={**lock,key:value};b=json.dumps(q).encode();refuse("DECISION_LOCK_REFUSE_"+key,lambda b=b:m.decision_lock_check(c,b,m.sha(b)))
ck("FIRST_VALID_SLOT",m.timing(t)==202702)
ck("FINAL_VALID_SLOT",m.timing(dt.datetime(2028,3,27,15,59,59,tzinfo=dt.timezone.utc))==202803)
for k,d in {"EARLY_MONTH":dt.datetime(2027,1,27,2,tzinfo=dt.timezone.utc),"AFTER_FINAL":dt.datetime(2028,4,27,2,tzinfo=dt.timezone.utc),"EARLY_DAY":dt.datetime(2027,2,26,2,tzinfo=dt.timezone.utc),"LATE_DAY":dt.datetime(2027,2,28,2,tzinfo=dt.timezone.utc),"LATE_HOUR":dt.datetime(2027,2,27,16,tzinfo=dt.timezone.utc)}.items():refuse(k,lambda d=d:m.timing(d))
def archive(rows,header=None,member=None,section=None,tail=True):
 txt=(section or m.SECTION)+"\n,"+",".join(header or m.COLS)+"\n"+"\n".join(rows)+("\n\nAverage Equal Weighted Returns -- Monthly\n" if tail else "")
 b=io.BytesIO()
 with zipfile.ZipFile(b,"w") as z:z.writestr(member or m.MEMBER,txt.encode("ascii"))
 return b.getvalue()
good=archive(["202612,1,2,3,4,5,6","202701,1,2,3,4,5,6"])
meta=m.source_metadata(c,good,t);ck("COHORT_ONLY_PRIVATE_STATE",list(meta["observations_private"])==["202701"] and meta["observations_private"]["202701"]["status"]=="COMPLETE")
ck("NO_VALUES_IN_METADATA",set(meta["observations_private"]["202701"])=={"status","row_sha256"})
missing=m.source_metadata(c,archive(["202612,1,2,3,4,5,6"]),t);ck("MISSING_NOT_ZERO",missing["observations_private"]=={})
invalid=m.source_metadata(c,archive(["202612,1,2,3,4,5,6","202701,1,2,-99.99,4,5,6"]),t);ck("INVALID_FIRST_ROW_HOLD",invalid["observations_private"]["202701"]["status"]=="OBSERVED_INVALID_HOLD")
invalid2=m.source_metadata(c,archive(["202612,1,2,3,4,5,6","202701,1,2,3,4,5"]),t);ck("MISSING_COLUMNS_HOLD",invalid2["observations_private"]["202701"]["status"]=="OBSERVED_INVALID_HOLD")
refuse("HEADER_UNVERIFIED_REFUSED",lambda:m.source_metadata(c,archive(["202612,1,2,3,4,5,6"],header=["x"]*6),t))
refuse("WRONG_ARCHIVE_MEMBER",lambda:m.source_metadata(c,archive(["202612,1,2,3,4,5,6"],member="other.csv"),t))
refuse("WRONG_SECTION",lambda:m.source_metadata(c,archive(["202612,1,2,3,4,5,6"],section="Wrong"),t))
refuse("FUTURE_INCOMPLETE_MONTH",lambda:m.source_metadata(c,archive(["202701,1,2,3,4,5,6","202702,1,2,3,4,5,6"]),t))
refuse("DUPLICATE_DATES",lambda:m.source_metadata(c,archive(["202701,1,2,3,4,5,6","202701,1,2,3,4,5,6"]),t))
refuse("GAPPED_DATES",lambda:m.source_metadata(c,archive(["202611,1,2,3,4,5,6","202701,1,2,3,4,5,6"]),t))
refuse("UNKNOWN_END",lambda:m.source_metadata(c,archive(["202612,1,2,3,4,5,6"],tail=False),t))
def rec(slot,meta):return {"slot":slot,"status":"PASS_LOCAL_SOURCE_METADATA_ONLY",**meta}
later=rec(202703,meta)
state=m.first_observation_states([rec(202702,invalid),later]);ck("INVALID_NEVER_REPLACED",state["202701"]["status"]=="OBSERVED_INVALID_HOLD" and state["202701"]["slot"]==202702)
state=m.first_observation_states([rec(202702,missing),later]);ck("ABSENT_LATER_FIRST_ACTUAL",state["202701"]["slot"]==202703)
state=m.first_observation_states([rec(202702,meta),later]);ck("COMPLETE_NEVER_REPLACED",state["202701"]["slot"]==202702)
state=m.first_observation_states([{"slot":202702,"status":"HOLD","http_status":200},later]);ck("AMBIGUOUS_EARLIER_HTTP200_HOLD",state["202701"]["status"]=="AMBIGUOUS_SOURCE_HOLD")
refuse("JOURNAL_DUPLICATE_OR_OUT_OF_ORDER",lambda:m.first_observation_states([later,later]))
term={"schema":"DF_FR_CIZ_SIZE_INVESTMENT_TERMS_V1","library_url":m.LIBRARY,"source_url":m.URL,"detail_url":m.DETAIL,"html_sha256":"1"*64,"http_status":200,"checked_utc":"2027-02-27T01:00:00Z","academic_private_use":True,"no_redistribution":True,"source_link_verified":True,"ciz_current_total_return_verified":True,"unit_percent_verified":True}
b=json.dumps(term).encode();m.terms_check(c,b,m.sha(b),t);ck("SAME_DAY_TERMS",True)
for key,value in [("checked_utc","2027-02-26T01:00:00Z"),("unit_percent_verified",False),("source_url",m.URL+"x")]:
 q={**term,key:value};b=json.dumps(q).encode();refuse("TERMS_REFUSE_"+key,lambda b=b:m.terms_check(c,b,m.sha(b),t))
class Response:
 status=200
 def __init__(self):
  self.headers=Message();self.headers["Content-Length"]=str(len(good))
 def __enter__(self):return self
 def __exit__(self,*args):pass
 def geturl(self):return m.URL
 def read(self,n):assert n==m.CAP+1;return good
fake=Mock(return_value=Response());receipt={"attempted":0}
b,d=m.request_once(c,fake,lambda:t,receipt);ck("ONE_MOCKED_GET_ONLY",b==good and fake.call_count==1 and receipt["attempted"]==1)
refuse("SECOND_GET_REFUSED_BEFORE_NETWORK",lambda:m.request_once(c,fake,lambda:t,receipt));ck("MOCK_CALL_COUNT_UNCHANGED",fake.call_count==1)
result={"status":"PASS_SYNTHETIC_SOURCE_CAPTURE_READINESS_ONLY","checks":checks,"check_count":len(checks),"source_code_sha256":m.sha((root/"capture-investment-r2.py").read_bytes()),"common_source_sha256":m.COMMON_SHA,"protocol_sha256":m.PROTOCOL_SHA,"actual_source_GET":0,"mock_GET":1,"real_observations":0,"scope":"Exact candidate synthetic schema only. Actual CIZ header/zip member not verified. No real source GET, scores, data publication or trading."}
b=json.dumps(result,sort_keys=True,separators=(",",":")).encode()
with (root/"synthetic-receipt-r2.json").open("xb") as f:f.write(b)
print(json.dumps({**result,"receipt_sha256":hashlib.sha256(b).hexdigest()}))
