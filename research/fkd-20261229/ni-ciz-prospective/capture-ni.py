"""Fixed prospective CIZ seven NI financing groups source capture only.
No current/raw fetch by default, no scoring, no target changes, no trading.
The fixed original KET09 R3 utilities are reused byte-for-byte.
"""
import argparse,datetime as dt,decimal,getpass,hashlib,importlib.util,io,json,os,pathlib,re,urllib.request,urllib.error,zipfile
COMMON_SHA="07b033a104a12db5af6924dc18f96239715c9941708b75d7c687cef35e18c646"
URL="https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/ftp/Portfolios_Formed_on_NI_CSV.zip"
LIBRARY="https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/data_library.html"
DETAIL="https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/Data_Library/det_port_form_NI.html"
MEMBER="Portfolios_Formed_on_NI.csv"
SECTIONS=("Average Value Weighted Returns -- Monthly","Value Weighted Returns -- Monthly")
# Legacy-style synthetic format is an exact hypothesis; actual CIZ format not yet observed.
COLS=["< 0","ZERO","Lo 20","Qnt 2","Qnt 3","Qnt 4","Hi 20","Lo 10","Dec 2","Dec 3","Dec 4","Dec 5","Dec 6","Dec 7","Dec 8","Dec 9","Hi 10"]
MONTHS=[202700+k for k in range(1,13)]+[202800+k for k in range(1,13)]
CAP=10_000_000
UTC=dt.timezone.utc
def need(ok,reason):
 if not ok:raise ValueError(reason)
def sha(b):return hashlib.sha256(b).hexdigest()
def load_common(path):
 need(path.is_file() and not path.is_symlink() and sha(path.read_bytes())==COMMON_SHA,"COMMON_PIN")
 spec=importlib.util.spec_from_file_location("fixed_ciz_source_utilities",path)
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
PROTOCOL_SHA="8092a6c69e600f28ccb90ea9f8ec529bda27d2d1ecc8fdaa85f12402dcb47e2a"
def timing(t):
 need(t.tzinfo==UTC,"UTC_REQUIRED")
 slot=t.year*100+t.month
 need(202702<=slot<=202903 and t.day==27 and 0<=t.hour<16,"CAPTURE_WINDOW")
 return slot
def protocol_check(common,raw,pin):
 need(pin==PROTOCOL_SHA and sha(raw)==PROTOCOL_SHA,"PROTOCOL_PIN")
 p=json.loads(raw);o=p["observation"];e=p["evaluation"];d=p["data_contract"]
 need(p["schema"]=="DF_FR_FIXED_PROSPECTIVE_AUTHOR_NI_FINANCING_TAIL_V1" and d["source_url"]==URL and o["source_url"]==URL,"PROTOCOL_SOURCE")
 need(o["target_months"]==[f"{m//100}-{m%100:02}" for m in MONTHS] and o["first_scheduled_utc"]=="2027-02-27T02:00:00Z" and o["last_scheduled_utc"]=="2029-03-27T02:00:00Z" and o["actual_utc_day"]==27 and o["actual_utc_time_start_inclusive"]=="00:00:00" and o["actual_utc_time_end_exclusive"]=="16:00:00" and o["max_get_per_window"]==1 and o["max_windows"]==26,"PROTOCOL_CLOCK")
 need(e["primary_cost_bp"]==25 and e["secondary_cost_bp"]==[0] and e["primary_contrast"]=="EW6_EX_P5_MINUS_EW7" and e["midperiod_score"] is False and p["mechanism"]["target_months"]==[f"{m//100}-{m%100:02}" for m in MONTHS] and [a["weights_exact"] for a in p["arms"]]==[["1/6"]*6+["0/1"]*2,["1/7"]*7+["0/1"]],"PROTOCOL_ARMS")
 defn=p["decision_lock"];need(defn["rule_only"] is True and defn["market_data_get_before_lock"]==0 and defn["deadline_utc_exclusive"]=="2027-01-01T00:00:00Z","PROTOCOL_LOCK")
def decision_lock_check(common,raw,pin):
 need(common.hex64(pin) and sha(raw)==pin,"DECISION_LOCK_PIN");x=json.loads(raw)
 need(type(x) is dict and set(x)=={"schema","protocol_sha256","fixed_commit","actual_lock_utc","rule_only","raw_get_before_lock"},"DECISION_LOCK_FIELDS")
 need(x["schema"]=="DF_FR_CIZ_NI_DECISION_LOCK_V1" and x["protocol_sha256"]==PROTOCOL_SHA and type(x["fixed_commit"]) is str and re.fullmatch(r"[0-9a-f]{40}",x["fixed_commit"]) is not None and x["rule_only"] is True and x["raw_get_before_lock"]==0,"DECISION_LOCK_IDENTITY")
 t=common.utc(x["actual_lock_utc"]);need(t<dt.datetime(2027,1,1,tzinfo=UTC),"DECISION_LOCK_LATE");return x
def terms_check(common,raw,pin,t):
 need(common.hex64(pin) and sha(raw)==pin,"TERMS_PIN");x=json.loads(raw)
 need(type(x) is dict and set(x)=={"schema","library_url","source_url","detail_url","html_sha256","http_status","checked_utc","academic_private_use","no_redistribution","source_link_verified","ciz_current_total_return_verified","ni_groups_verified","unit_percent_verified"},"TERMS_FIELDS")
 need(x["schema"]=="DF_FR_CIZ_NI_TERMS_V1" and x["library_url"]==LIBRARY and x["source_url"]==URL and x["detail_url"]==DETAIL and x["http_status"]==200 and common.hex64(x["html_sha256"]),"TERMS_SOURCE")
 for k in ("academic_private_use","no_redistribution","source_link_verified","ciz_current_total_return_verified","ni_groups_verified"):need(x[k] is True,"TERMS_HOLD")
 need(type(x["unit_percent_verified"]) is bool,"UNIT_VERIFICATION_FLAG")
 checked=common.utc(x["checked_utc"]);need(checked<=t and checked.date()==t.date(),"TERMS_CLOCK")
 return x
def source_metadata(common,raw,received):
 slot=timing(received);need(len(raw)<=CAP and raw.startswith(b"PK\x03\x04"),"ZIP_CONTRACT")
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  files=z.infolist();need(len(files)==1 and not files[0].is_dir() and files[0].filename==MEMBER and files[0].file_size<=CAP,"ZIP_MEMBER")
  f=files[0];text=z.read(f).decode("ascii")
  member={"member_name":f.filename,"member_bytes":f.file_size,"member_crc32":format(f.CRC,"08x")}
 lines=text.splitlines();markers=[i for i,l in enumerate(lines) if l.strip() in SECTIONS];need(len(markers)==1,"MONTHLY_SECTION");section=lines[markers[0]].strip()
 i=markers[0]+1
 while i<len(lines) and not lines[i].strip():i+=1
 need(i<len(lines) and [x.strip() for x in lines[i].split(",")]==[""]+COLS,"MONTHLY_HEADER")
 dates=[];obs={};i+=1
 while i<len(lines):
  line=lines[i];cols=line.split(",");token=cols[0].strip()
  if not re.fullmatch(r"\d{6}",token):break
  d=int(token);need(190001<=d<=220012 and 1<=d%100<=12,"DATE")
  need(d<slot,"FUTURE_OR_INCOMPLETE_MONTH")
  dates.append(d)
  if d in MONTHS:
   # Capture only private row hash + state, not values. An invalid first
   # row never becomes later eligible by a revised row.
   good=len(cols)==18
   if good:
    for v in cols[1:8]:
     s=v.strip()
     if not re.fullmatch(r"[+-]?\d{1,8}(?:\.\d{1,10})?",s):good=False;break
     n=decimal.Decimal(s)
     if n in (decimal.Decimal("-99.99"),decimal.Decimal("-999")) or not -100<n<=1000000:good=False;break
   obs[str(d)]={"status":"COMPLETE" if good else "OBSERVED_INVALID_HOLD","row_sha256":sha(line.encode("ascii"))}
  else:need(len(cols)==18,"COLUMN_COUNT")
  i+=1
 need(len(dates)>=1 and len(set(dates))==len(dates) and all(common.shift(b,-1)==a for a,b in zip(dates,dates[1:])),"DATE_SEQUENCE")
 # Unknown interposed malformed row or silently truncated data section is HOLD.
 while i<len(lines) and not lines[i].strip():i+=1
 need(i<len(lines) and lines[i].strip() in ("Average Equal Weighted Returns -- Monthly","Equal Weighted Returns -- Monthly"),"MONTHLY_END_UNKNOWN")
 return {**member,"section":section,"columns":COLS,"selected_columns":list(range(1,8)),"date_count":len(dates),"first_month":dates[0],"latest_month":dates[-1],"unit":"PERCENT_MONTHLY_SIMPLE_TOTAL_RETURN_AUTHOR_CONTRACT","observations_private":obs,"format_scope":"EXACT_LEGACY_STYLE_EXPECTATION_MATCHED_NOT_GENERAL_CIZ_PARSER"}
def request_once(common,opener,clock,receipt):
 timing(clock());receipt["attempted"]+=1;need(receipt["attempted"]==1,"ONE_REQUEST_ONLY")
 with opener(urllib.request.Request(URL,method="GET"),timeout=30) as r:
  receipt.update({"http_status":r.status,"content_length_header":r.headers.get("Content-Length"),"content_type":r.headers.get_content_type(),"last_modified":r.headers.get("Last-Modified"),"etag":r.headers.get("ETag")})
  need(r.status==200 and r.geturl()==URL,"HTTP_IDENTITY")
  raw=r.read(CAP+1);received=clock();receipt["received_utc"]=common.iso(received)
 need(len(raw)<=CAP,"SIZE_CAP")
 if receipt["content_length_header"] is not None:need(int(receipt["content_length_header"])==len(raw),"CONTENT_LENGTH")
 need(raw.startswith(b"PK\x03\x04"),"NOT_ZIP")
 return raw,received
def first_observation_states(ordered_receipts):
 # Pure projection over independently verified, complete chronological actual
 # receipt journal. Does not authenticate omitted journal entries.
 states={};old=None
 for rec in ordered_receipts:
  slot=rec["slot"];need(type(slot) is int and 202702<=slot<=202903 and 1<=slot%100<=12 and (old is None or slot>old),"JOURNAL_ORDER");old=slot
  if rec["status"]!="PASS_LOCAL_SOURCE_METADATA_ONLY":
   # A received but structurally unqualified raw archive might already contain
   # an earlier cohort row; preserve ambiguity rather than prefer a revision.
   if rec.get("raw_sha256") is not None or rec.get("http_status")==200:
    for d in MONTHS:
     if d<slot and str(d) not in states:states[str(d)]={"slot":slot,"status":"AMBIGUOUS_SOURCE_HOLD","row_sha256":None}
   continue
  for k,row in rec["observations_private"].items():
   d=int(k);need(d in MONTHS and d<slot,"OBSERVATION_SCOPE")
   need(row["status"] in ("COMPLETE","OBSERVED_INVALID_HOLD"),"OBSERVATION_STATUS")
   if k not in states:states[k]={"slot":slot,"status":row["status"],"row_sha256":row["row_sha256"]}
 return states
def qualify_received(common,raw,received,slot,terms,terms_pin,receipt):
 # The caller has already stored/pinned exact raw bytes. False permits
 # receipt custody only: do not parse the archive or choose any later vintage.
 need(timing(received)==slot,"SLOT_CHANGED")
 q=terms_check(common,terms,terms_pin,received)
 receipt["unit_percent_verified"]=q["unit_percent_verified"]
 if not q["unit_percent_verified"]:
  receipt["unit_status"]="UNVERIFIED_RAW_QUARANTINE"
  raise ValueError("UNIT_UNVERIFIED_RAW_QUARANTINE")
 receipt["unit_status"]="EXTERNALLY_VERIFIED_PERCENT"
 receipt.update(source_metadata(common,raw,received))
 receipt["status"]="PASS_LOCAL_SOURCE_METADATA_ONLY"
def main():
 p=argparse.ArgumentParser()
 for k in ("common","protocol","decision-lock","terms-recheck","private-root"):p.add_argument("--"+k,type=pathlib.Path,required=True)
 for k in ("protocol-sha256","decision-lock-sha256","terms-recheck-sha256","expected-user"):p.add_argument("--"+k,required=True)
 p.add_argument("--execute-approved-local",action="store_true");a=p.parse_args();os.umask(0o077)
 common=load_common(a.common)
 need(a.execute_approved_local and getpass.getuser()==a.expected_user and os.getuid()!=0,"USER_OR_APPROVAL")
 need(all(x.is_file() and not x.is_symlink() for x in (a.protocol,a.decision_lock,a.terms_recheck)),"INPUT_FILE")
 t=common.now();slot=timing(t);prot=a.protocol.read_bytes();terms=a.terms_recheck.read_bytes()
 protocol_check(common,prot,a.protocol_sha256);lock=decision_lock_check(common,a.decision_lock.read_bytes(),a.decision_lock_sha256);q=terms_check(common,terms,a.terms_recheck_sha256,t)
 root=a.private_root;need(root.resolve()==pathlib.Path("/home/northstarlab/df-fr-fkd-ni-ciz-prospective-20261229-private/captures") and root.is_dir() and not root.is_symlink() and root.stat().st_mode&0o777==0o700,"PRIVATE_ROOT")
 d=root/str(slot);d.mkdir(mode=0o700,exist_ok=False)
 attempt={"schema":"DF_FR_CIZ_NI_CAPTURE_RECEIPT_V1","slot":slot,"status":"ONE_REQUEST_ATTEMPT_LOCK","start_utc":common.iso(t),"url":URL,"request_count_max":1,"protocol_sha256":a.protocol_sha256,"decision_lock_sha256":a.decision_lock_sha256,"decision_lock_commit":lock["fixed_commit"],"terms_recheck_sha256":a.terms_recheck_sha256,"terms_checked_utc":q["checked_utc"],"source_code_sha256":sha(pathlib.Path(__file__).read_bytes()),"common_code_sha256":COMMON_SHA}
 common.js(d/"attempt.json",attempt);common.write_exclusive(d/"terms-recheck.json",terms)
 receipt={**attempt,"attempted":0,"status":"HOLD","market_rows_output":0,"score_calls":0}
 try:
  start=common.now();need(timing(start)==slot,"SLOT_CHANGED");terms_check(common,terms,a.terms_recheck_sha256,start);receipt["request_started_utc"]=common.iso(start)
  raw,received=request_once(common,urllib.request.build_opener(common.NoRedirect).open,common.now,receipt)
  common.write_exclusive(d/"source.zip",raw);need((d/"source.zip").read_bytes()==raw and (d/"source.zip").stat().st_mode&0o777==0o600,"PRIVATE_SOURCE_PIN")
  receipt.update({"raw_sha256":sha(raw),"bytes":len(raw),"raw_mode":"0600"})
  qualify_received(common,raw,received,slot,terms,a.terms_recheck_sha256,receipt)
 except urllib.error.HTTPError as e:receipt.update({"http_status":e.code,"error":"HTTP_REFUSED"})
 except ValueError as e:receipt["error"]=str(e) if re.fullmatch(r"[A-Z_]+",str(e)) else "CONTRACT_VALUE"
 except Exception as e:receipt["error"]="NETWORK_OR_STRUCTURE_"+type(e).__name__
 receipt["end_utc"]=common.iso(common.now());common.js(d/"receipt.json",receipt)
 public={k:v for k,v in receipt.items() if k!="observations_private"};public["cohort_rows_observed"]=len(receipt.get("observations_private",{}))
 print(json.dumps(public,sort_keys=True))
 return 0 if receipt["status"]=="PASS_LOCAL_SOURCE_METADATA_ONLY" else 2
if __name__=="__main__":raise SystemExit(main())
