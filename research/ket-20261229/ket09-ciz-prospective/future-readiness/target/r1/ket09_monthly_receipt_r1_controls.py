"""Focused new KET09 V2/R1 future receipt controls; no real inputs or target locks."""
import argparse,copy,datetime as dt,hashlib,json,os
from pathlib import Path
import ket09_monthly_continuation_r1 as G
PIN="074ff33ec5e8e6f3a09d38ba24f0486d43f53315405f55c97d48d9646a0c9436"
def main(out):
 need=lambda v,r: None if v else (_ for _ in ()).throw(AssertionError(r))
 need(hashlib.sha256(Path(G.__file__).read_bytes()).hexdigest()==PIN,"SOURCE_PIN")
 m=202702;now=dt.datetime(2027,1,28,12,tzinfo=dt.timezone.utc)
 a={"url":G.SOURCE_URL,"raw_sha256":"1"*64,"bytes":119077,"protocol_sha256":G.PROTOCOL_SHA,"protocol_commit":G.PROTOCOL_COMMIT,"protocol_blob":G.PROTOCOL_BLOB,"status":"PASS_LOCAL_SOURCE_METADATA_ONLY","attempted":1,"http_status":200,"target_locks":0,"score_calls":0,"market_rows_output":0,"raw_mode":"0600","latest_month":202611,"columns":G.NAMES,"section":"Average Value Weighted Returns -- Monthly","ciz_identity":"OFFICIAL_CURRENT_AUTHOR_URL_AND_2025_RELEASE_DECLARATION","prior_terms_html_sha256":"3"*64,"terms":"synthetic test only, current reviewed terms","source_code_sha256":"4"*64,"received_utc":"2027-01-28T11:00:00Z","phase":"TARGET","target_month":m,"required_cutoff_month":202611,"fixed_feature_window_available_labels":True,"unit":"PERCENT_MONTHLY_SIMPLE_TOTAL_RETURN_AUTHOR_CONTRACT_NOT_VALUE_PARSED","terms_recheck_sha256":"5"*64,"terms_recheck_received_utc":"2027-01-28T10:55:00Z","initial_terms_html_sha256":"94625eb857a0615be01c91a9e96e09be748130b0845e3d28a2640335299947c0"}
 checks=[]
 def ck(k,v):need(v,k);checks.append(k)
 def reject(k,update,delete=None,reason=None,clock=now):
  x=copy.deepcopy(a);x.update(update)
  if delete:x.pop(delete)
  try:G.source_receipt(x,m,clock)
  except (ValueError,KeyError,TypeError) as e:ck(k,reason is None or str(e)==reason)
  else:raise AssertionError(k+"_ACCEPTED")
 r=G.source_receipt(a,m,now);ck("VALID_TARGET_CURRENT_TERMS_NOT_LEGACY_HASH",r["source_sha256"]==a["raw_sha256"] and r["source_release_time"]=="UNKNOWN")
 reject("FINAL_CATCHUP_NEVER_TARGET",{"phase":"FINAL_CATCHUP","target_month":None},reason="ACQUISITION_TARGET_PHASE_OR_WINDOW")
 reject("WRONG_TARGET_MONTH",{"target_month":202703},reason="ACQUISITION_TARGET_PHASE_OR_WINDOW")
 reject("WRONG_CUTOFF",{"required_cutoff_month":202610},reason="ACQUISITION_TARGET_PHASE_OR_WINDOW")
 reject("INCOMPLETE_TARGET_FLAG",{"fixed_feature_window_available_labels":False},reason="ACQUISITION_TARGET_PHASE_OR_WINDOW")
 reject("EARLIER_ONLY_STILL_METADATA_PASS_BUT_TARGET_REFUSAL",{"latest_month":202610,"fixed_feature_window_available_labels":False},reason="ACQUISITION_FEATURES")
 reject("WRONG_UNIT",{"unit":"EXCESS_RETURN"},reason="ACQUISITION_TARGET_PHASE_OR_WINDOW")
 reject("MISSING_RECHECK_PIN",{},delete="terms_recheck_sha256",reason="ACQUISITION_TERMS_EVIDENCE")
 reject("WRONG_INITIAL_HTML_ANCHOR",{"initial_terms_html_sha256":"0"*64},reason="ACQUISITION_TERMS_EVIDENCE")
 reject("STALE_TERMS_DAY",{"terms_recheck_received_utc":"2027-01-27T23:59:59Z"},reason="ACQUISITION_TERMS_CLOCK")
 reject("FUTURE_RECHECK",{"terms_recheck_received_utc":"2027-01-28T11:00:01Z"},reason="ACQUISITION_TERMS_CLOCK")
 reject("CURRENT_INCOMPLETE_LABEL",{"latest_month":202701},reason="ACQUISITION_OR_LOCK_TIME")
 reject("EARLY_PRECEDING_MONTH",{"received_utc":"2026-12-31T11:00:00Z","terms_recheck_received_utc":"2026-12-31T10:55:00Z"},reason="ACQUISITION_OR_LOCK_TIME")
 reject("NON_UTC_WIRE_FORMAT",{"received_utc":"2027-01-28T11:00:00+00:00"},reason="ACQUISITION_UTC_FORMAT")
 reject("LATE_LOCK_CLOCK",{},reason="ACQUISITION_OR_LOCK_TIME",clock=dt.datetime(2027,2,1,tzinfo=dt.timezone.utc))
 reject("CAP_OVER_10M",{"bytes":10000001},reason="ACQUISITION_ID")
 # Same legal metadata may carry unrelated added fields; fixed source caller
 # receipt SHA still independently required, not authenticated by this parser.
 b=copy.deepcopy(a);b["extra_producer_metadata"]="synthetic";ck("ADDITIVE_METADATA_TOLERANCE",G.source_receipt(b,m,now)==r)
 os.umask(0o077);out.mkdir(mode=0o700,exist_ok=False)
 result={"status":"PASS_FOCUSED_V2_R1_RECEIPT_CONTROLS","compiler_sha256":PIN,"prior_v2_sha256":"388c45d1f705f472cf20262597b03525ae8f89951183ad49e28f3f18a67539c3","prior_23_controls_receipt_sha256":"c30d1e3fe04b667dc56ee8063b755b4c61fbbe529a2a5ceec19ee1f714454886","checks":checks,"check_count":len(checks),"actual_source_reads":0,"actual_prior_target_reads":0,"actual_feb_locks":0,"economic_runs":0,"real_orders":0}
 h=G.save(out/"receipt.json",result);print(json.dumps({"status":result["status"],"checks":len(checks),"receipt_sha256":h}))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);main(p.parse_args().output)
