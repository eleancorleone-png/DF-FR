"""Focused R3 unit-quarantine tests; no real requests, no old 37 rerun."""
import argparse,datetime as dt,hashlib,importlib.util,json,pathlib,os
from unittest.mock import Mock,patch
p=argparse.ArgumentParser();p.add_argument("--root",required=True,type=pathlib.Path);p.add_argument("--lock",required=True,type=pathlib.Path);a=p.parse_args()
root=a.root
s=importlib.util.spec_from_file_location("capture_investment_r3",root/"capture-investment-r3.py");m=importlib.util.module_from_spec(s);s.loader.exec_module(m);c=m.load_common(root/"fixed-ciz-source-r3.py")
checks=[]
def ck(k,v):assert v,k;checks.append(k)
def refuse(k,f):
 try:f()
 except ValueError as e:checks.append(k);return str(e)
 raise AssertionError(k)
lock=a.lock.read_bytes();lock_sha=m.sha(lock)
ck("ACTUAL_FIXED_PROOF_GIT_BLOB",hashlib.sha1(b"blob "+str(len(lock)).encode()+b"\x00"+lock).hexdigest()=="44ad495b4b58e4391d74ce853ff770873798dce5")
proof=m.decision_lock_check(c,lock,lock_sha)
ck("ACTUAL_FIXED_RULE_LOCK",proof["fixed_commit"]=="55426c80106b5099ae2116990a30fb13eab4c5d8" and proof["actual_lock_utc"]=="2026-12-29T03:19:59Z")
t=dt.datetime(2027,2,27,2,tzinfo=dt.timezone.utc)
base={"schema":"DF_FR_CIZ_SIZE_INVESTMENT_TERMS_V1","library_url":m.LIBRARY,"source_url":m.URL,"detail_url":m.DETAIL,"html_sha256":"1"*64,"http_status":200,"checked_utc":"2027-02-27T01:00:00Z","academic_private_use":True,"no_redistribution":True,"source_link_verified":True,"ciz_current_total_return_verified":True,"unit_percent_verified":False}
def terms(x):b=json.dumps(x).encode();return b,m.sha(b)
b,h=terms(base);ck("UNVERIFIED_UNIT_PRECHECK_ONLY",m.terms_check(c,b,h,t)["unit_percent_verified"] is False)
for k in ("academic_private_use","no_redistribution","source_link_verified","ciz_current_total_return_verified"):
 x,z=terms({**base,k:False});refuse("LEGAL_REQUIREMENT_STILL_REFUSED_"+k,lambda x=x,z=z:m.terms_check(c,x,z,t))
x,z=terms({**base,"unit_percent_verified":"false"});refuse("NONBOOLEAN_UNIT_REFUSED",lambda:m.terms_check(c,x,z,t))
x,z=terms({**base,"checked_utc":"2027-02-26T01:00:00Z"});refuse("STALE_TERMS_STILL_REFUSED",lambda:m.terms_check(c,x,z,t))
# Physical custody only for plainly synthetic bytes (not an archive or any actual returns).
os.umask(0o077);q=root/"synthetic-quarantine-r3";q.mkdir(mode=0o700,exist_ok=False)
raw=b"PK\x03\x04synthetic-only-unverified";c.write_exclusive(q/"synthetic-source.zip",raw)
receipt={"status":"HOLD","raw_sha256":m.sha(raw),"bytes":len(raw),"raw_mode":"0600","received_utc":c.iso(t)}
with patch.object(m,"source_metadata",side_effect=AssertionError("UNVERIFIED_UNIT_MUST_NOT_PARSE")) as spy:
 why=refuse("UNVERIFIED_UNIT_QUARANTINE",lambda:m.qualify_received(c,raw,t,202702,b,h,receipt));ck("UNVERIFIED_UNIT_NO_PARSE",spy.call_count==0 and why=="UNIT_UNVERIFIED_RAW_QUARANTINE")
ck("NO_ELIGIBLE_OUTCOME",receipt["status"]=="HOLD" and receipt["unit_percent_verified"] is False and receipt["unit_status"]=="UNVERIFIED_RAW_QUARANTINE" and "observations_private" not in receipt)
ck("EXACT_PRIVATE_BYTES_RETAINED",(q/"synthetic-source.zip").read_bytes()==raw and (q/"synthetic-source.zip").stat().st_mode&0o777==0o600 and receipt["raw_sha256"]==m.sha(raw))
known={"status":"PASS_LOCAL_SOURCE_METADATA_ONLY","slot":202703,"observations_private":{"202701":{"status":"COMPLETE","row_sha256":"a"*64}}}
state=m.first_observation_states([{**receipt,"slot":202702},known])
ck("LATER_REVISION_CANNOT_REPLACE_QUARANTINE",state["202701"]["status"]=="AMBIGUOUS_SOURCE_HOLD" and state["202701"]["slot"]==202702)
x,z=terms({**base,"unit_percent_verified":True});r2={"status":"HOLD"}
with patch.object(m,"source_metadata",return_value={"synthetic_marker":True}) as spy:
 m.qualify_received(c,b"synthetic",t,202702,x,z,r2);ck("VERIFIED_UNIT_STILL_REQUIRES_PARSER",spy.call_count==1 and r2["status"]=="PASS_LOCAL_SOURCE_METADATA_ONLY" and r2["unit_percent_verified"] is True)
ck("OLD_R2_ARCHIVE_IMMUTABLE",m.sha((root/"capture-investment-r2.py").read_bytes())=="110ff39eb583c9297ccb1daf6750b01cb5594a59cc84dc5c522cd8d51ceee3e6" and m.sha((root/"synthetic-receipt-r2.json").read_bytes())=="fe9e13e474c34feafd0e44b2b98dc14b3511d72d2becd22e015f05aef6fe562e")
result={"status":"PASS_FOCUSED_UNIT_QUARANTINE_SYNTHETIC_ONLY","checks":checks,"check_count":len(checks),"actual_source_GET":0,"parser_called_for_unverified_unit":0,"real_observations":0,"source_sha256":m.sha((root/"capture-investment-r3.py").read_bytes()),"lock_sha256":lock_sha,"scope":"No real source request or scoring. Unit unknown permits legal bytes custody only, not parsing or outcome. Eventual release requires externally reviewed same raw hash and receipt; not implemented automatically. Original 37 controls not rerun."}
raw_out=json.dumps(result,sort_keys=True,separators=(",",":")).encode()
with (root/"unit-quarantine-r3-receipt.json").open("xb") as f:f.write(raw_out)
print(json.dumps({**result,"receipt_sha256":m.sha(raw_out)}))
