"""KET09 pre-registered Jan 2027 exploratory target lock only.
Private official CIZ source; no outcomes, economic scoring, execution or publication.
"""
import argparse,csv,datetime as dt,hashlib,io,json,math,os,re,stat,zipfile
from decimal import Decimal
from pathlib import Path
from df_fr_runtime import faber_kernel as K,contract as C
PROTOCOL_COMMIT="c067a94e545998b633b2105041066ae6e92a3633"
PROTOCOL_BLOB="ef09b2d83846d3964e2240467370bcb94ab1e585"
PROTOCOL_SHA="264df39e32bc244d863a824fb5ab31ed3c50ea3236c038cde3e95fda5613ec74"
KERNEL_SHA="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697"
SOURCE_URL="https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/10_Industry_Portfolios_CSV.zip"
SOURCE_SHA="33f09b685ca024356d8240c4e9c7be3d4c445687a275714b9b94d64aefbb1ad1"
SOURCE_BYTES=119077
RECEIPT_SHA="167ce6fa5368ca661fb562abd3a405b068299a6ca66e0e8cb9fe23831c893251"
RECEIPT_BYTES=1932
NAMES=["nodur","durbl","manuf","enrgy","hitec","telcm","shops","hlth","utils","other"]
MONTH=202701;SCORE_SENTINEL=202611;FEATURES=[202511,202512]+list(range(202601,202611));CUTOFF=FEATURES[-1]
DEADLINE=dt.datetime(2027,1,1,tzinfo=dt.timezone.utc)
SEED="DF-FR-KET09-CIZ-RANK-BLIND-2027-V1"
MARKER=re.compile(r"average\s+value\s+weighted\s+returns\s*[-\u2013]+\s*monthly",re.I)
def need(x,r):
 if not x:raise ValueError(r)
def sha(b):return hashlib.sha256(b).hexdigest()
def now():return dt.datetime.now(dt.timezone.utc)
def utc(x):
 need(type(x) is str,"ACQUISITION_TIME")
 t=dt.datetime.fromisoformat(x.replace("Z","+00:00"));need(t.tzinfo is not None,"ACQUISITION_TIME_ZONE")
 return t.astimezone(dt.timezone.utc)
def pin():
 need(sha(Path(K.__file__).read_bytes())==KERNEL_SHA,"KERNEL_PIN")
def private_read(p,size,h):
 st=p.lstat();need(stat.S_ISREG(st.st_mode) and st.st_mode&0o077==0 and st.st_size==size,"PRIVATE_FILE_MODE_SIZE")
 b=p.read_bytes();need(sha(b)==h,"PRIVATE_FILE_PIN");return b
def save(p,x):
 b=C.canonical(x);fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0),0o600)
 with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 need(p.read_bytes()==b,"LOCK_READBACK")
 return sha(b)
def features(raw):
 rows={};marker=False;header=False;last=0
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  infos=z.infolist();need(len(infos)==1 and not infos[0].is_dir() and infos[0].filename.lower().endswith(".csv") and infos[0].file_size<=10000000,"ZIP_STRUCTURE")
  with z.open(infos[0],"r") as member,io.TextIOWrapper(member,encoding="utf-8-sig",errors="strict",newline="") as lines:
   for line in lines:
    if not marker:
     if MARKER.fullmatch(line.strip()):marker=True
     continue
    # Stop at first later date before parsing any return field.
    if header:
     m0=line.split(",",1)[0].strip()
     if re.fullmatch(r"\d{6}",m0):
      m=int(m0);need(1<=m%100<=12 and m>last,"MONTH_ORDER");last=m
      if m>CUTOFF:break
      if m<FEATURES[0]:continue
      values=[v.strip() for v in next(csv.reader([line]))]
      need(len(values)==11 and values[0]==m0,"FEATURE_ROW_WIDTH")
      rr=[]
      for v in values[1:]:
       d=Decimal(v);need(d.is_finite() and d not in (Decimal("-99.99"),Decimal("-999")) and d>-100,"FEATURE_MISSING_OR_DOMAIN")
       r=float(d/100);need(math.isfinite(r),"FEATURE_RETURN_FLOAT");rr.append(r)
      need(m in FEATURES,"FEATURE_DATE");rows[m]=rr
     elif last:
      break # first table ended; cannot continue into another table
     elif line.strip():
      raise ValueError("MONTHLY_TABLE_START")
    else:
     v=[x.strip() for x in next(csv.reader([line]))]
     if len(v)==11 and not v[0] and [x.lower() for x in v[1:]]==NAMES:header=True
     elif line.strip():raise ValueError("INDUSTRY_HEADER")
 need(marker and header and list(rows)==FEATURES,"EXACT_12_FEATURE_MONTHS")
 return rows
def rank_targets(rows):
 pin();need(list(rows)==FEATURES and all(len(v)==10 and all(type(x) is float and math.isfinite(x) for x in v) for v in rows.values()),"FEATURE_GRID")
 # Nov observation-label sentinel gives old scores index 12; effective target
 # Jan is separate. No Nov/Dec/Jan return exists in the compiler prefix.
 prefix={**rows,SCORE_SENTINEL:None};score=K.scores(prefix,SCORE_SENTINEL,"combo");need(len(score)==10 and all(math.isfinite(x) for x in score),"SCORE_DOMAIN")
 rank=sorted(range(10),key=lambda j:(-score[j],j))
 neutral=sorted(range(10),key=lambda j:(sha(f"{SEED}|{MONTH:06d}|{j}".encode("utf8")),j))
 def encoded(selected):
  need(len(selected)==3,"TOP3");return ["1/3" if j in selected else "0/1" for j in range(10)]
 strict={j for j,w in enumerate(K.weights(score,3)) if w>0}
 kh=K.policy(rank,set());ns=set(neutral[:3]);nh=K.policy(neutral,set())
 need(strict==set(rank[:3])==kh and ns==nh,"INITIALIZATION_PARITY")
 return {"ranks":{"K":rank,"N":neutral},"states":{"K_hold5":sorted(kh),"N_hold5":sorted(nh)},"target_weights":{"K_strict":encoded(strict),"K_hold5":encoded(kh),"N_strict":encoded(ns),"N_hold5":encoded(nh),"EW":["1/10"]*10}}
def synthetic_zip(lines):
 b=io.BytesIO()
 with zipfile.ZipFile(b,"w",compression=zipfile.ZIP_DEFLATED) as z:z.writestr("fixture.csv","\n".join(lines)+"\n")
 return b.getvalue()
def selftest(out):
 os.umask(0o077);out.mkdir(mode=0o700,exist_ok=False)
 lines=["Synthetic fixture","Average Value Weighted Returns -- Monthly",","+",".join(NAMES)]
 lines += [str(m)+","+",".join(str(j) for j in range(10)) for m in FEATURES]
 lines += ["202611,UNPARSEABLE_LATER_VALUES_NOT_READ","Average Equal Weighted Returns -- Monthly"]
 checks=[]
 def ck(k,v):need(v,k);checks.append(k)
 def refuse(x):
  try:features(synthetic_zip(x))
  except (ValueError,ArithmeticError):return True
  return False
 rows=features(synthetic_zip(lines));ck("EXACT_FEATURE_MONTHS",list(rows)==FEATURES)
 ck("PERCENT_TO_DECIMAL",rows[FEATURES[0]][9]==.09)
 z=rank_targets(rows)
 ck("KNOWN_MONOTONE_K_RANK",z["ranks"]["K"]==list(reversed(range(10))))
 ck("BLIND_DETERMINISTIC",z["ranks"]["N"]==sorted(range(10),key=lambda j:(sha(f"{SEED}|202701|{j}".encode()),j)))
 ck("INITIAL_STRICT_HOLD5",z["target_weights"]["K_strict"]==z["target_weights"]["K_hold5"] and z["target_weights"]["N_strict"]==z["target_weights"]["N_hold5"])
 b=lines.copy();b[3]=b[3].replace(",0,",",-99.99,",1);ck("MISSING_SENTINEL_REFUSES",refuse(b))
 b=lines.copy();b.pop(3);ck("GAP_REFUSES",refuse(b))
 b=lines.copy();b[1]="Average Equal Weighted Returns -- Monthly";ck("WRONG_TABLE_REFUSES",refuse(b))
 b=lines.copy();b[2]=b[2].replace("nodur,durbl","durbl,nodur");ck("WRONG_ORDER_REFUSES",refuse(b))
 b=lines.copy();b[4]=b[3];ck("DUPLICATE_FEATURE_REFUSES",refuse(b))
 ck("LATER_SENTINEL_NOT_PARSED",len(rows)==12)
 r={"status":"PASS_PRE_TARGET_CONTROLS","checks":checks,"check_count":len(checks),"protocol_sha256":PROTOCOL_SHA,"kernel_sha256":KERNEL_SHA,"actual_source_reads":0,"actual_targets_locked":0,"economic_runs":0}
 h=save(out/"receipt.json",r);print(json.dumps({"status":r["status"],"checks":len(checks),"receipt_sha256":h}))
def actual(a):
 os.umask(0o077);pin();a.output.mkdir(mode=0o700,exist_ok=False)
 # Receipt is an exact preverified private artifact from the authorized
 # acquisition seat. No inference of source release time from calendar labels.
 need(now()<DEADLINE,"TARGET_LOCK_DEADLINE")
 prov=private_read(a.receipt,RECEIPT_BYTES,RECEIPT_SHA);receipt=json.loads(prov)
 need(type(receipt) is dict,"ACQUISITION_RECEIPT")
 # Explicit field mapping comes from the acquisition receipt schema, not arbitrary
 # values: exact hash/bytes/URL and actual completed UTC time.
 need(receipt["raw_sha256"]==SOURCE_SHA and receipt["bytes"]==SOURCE_BYTES and receipt["url"]==SOURCE_URL and receipt["protocol_sha256"]==PROTOCOL_SHA and receipt["protocol_commit"]==PROTOCOL_COMMIT and receipt["protocol_blob"]==PROTOCOL_BLOB and receipt["status"]=="PASS_LOCAL_SOURCE_METADATA_ONLY" and receipt["attempted"]==1 and receipt["http_status"]==200 and receipt["target_locks"]==0 and receipt["score_calls"]==0 and receipt["latest_month"]==CUTOFF and [x.lower() for x in receipt["columns"]]==NAMES and receipt["section"]=="Average Value Weighted Returns -- Monthly" and receipt["ciz_identity"]=="OFFICIAL_CURRENT_AUTHOR_URL_AND_2025_RELEASE_DECLARATION" and receipt["prior_terms_html_sha256"]=="94625eb857a0615be01c91a9e96e09be748130b0845e3d28a2640335299947c0","ACQUISITION_RECEIPT_SOURCE")
 received=utc(receipt["received_utc"]);need(received<=now()<DEADLINE,"RECEIVED_BEFORE_LOCK")
 raw=private_read(a.source,SOURCE_BYTES,SOURCE_SHA);rows=features(raw);targets=rank_targets(rows)
 # No feature returns or scores retained in output; target/private ranks/states only.
 source={"url":SOURCE_URL,"source_sha256":SOURCE_SHA,"source_bytes":SOURCE_BYTES,"receipt_sha256":RECEIPT_SHA,"actual_acquisition_utc":received.isoformat(),"dataset":"CURRENT_CIZ_10_INDUSTRY_MONTHLY_AVERAGE_VALUE_WEIGHTED_TOTAL_RETURN","source_release_time":"UNKNOWN"}
 lock_time=now();need(received<=lock_time<DEADLINE,"LATE_TARGET_LOCK")
 lock={"schema":"DF_FR_KET09_JAN_TARGET_LOCK_V1","protocol_commit":PROTOCOL_COMMIT,"protocol_blob":PROTOCOL_BLOB,"protocol_sha256":PROTOCOL_SHA,"compiler_sha256":sha(Path(__file__).read_bytes()),"kernel_sha256":KERNEL_SHA,"source":source,"target_month":MONTH,"feature_months":FEATURES,"feature_cutoff":CUTOFF,"score_sentinel_observation_label":SCORE_SENTINEL,"target_lock_started_utc":lock_time.isoformat(),"deadline_utc":DEADLINE.isoformat(),"availability":"Actual vintage received before lock; per-row first publication UNKNOWN","rank_rule":"combo prior 1/3/6/9/12 compound windows","neutral_seed":SEED,"targets":targets,"decision_eligible":False,"real_execution_authorized":False}
 h=save(a.output/"jan-targets-private.json",lock);finished=now()
 need(finished<DEADLINE,"LOCK_COMPLETED_LATE_HOLD")
 # Metadata/aggregate only. No target vectors, states, per-period rows or scores.
 r={"status":"LOCKED_JAN2027_EXPLORATORY_TARGETS_ONLY","protocol_commit":PROTOCOL_COMMIT,"protocol_blob":PROTOCOL_BLOB,"protocol_sha256":PROTOCOL_SHA,"compiler_sha256":lock["compiler_sha256"],"kernel_sha256":KERNEL_SHA,"source":source,"target_month":MONTH,"feature_cutoff":CUTOFF,"score_sentinel_observation_label":SCORE_SENTINEL,"feature_month_count":12,"risk_sleeves":10,"policy_slots":{"K":2,"N":2,"EW_reference":1},"initial_strict_hold5_identical_within_each_arm":True,"target_lock_sha256":h,"private_lock_bytes":(a.output/"jan-targets-private.json").stat().st_size,"actual_lock_started_utc":lock_time.isoformat(),"actual_lock_finished_utc":finished.isoformat(),"deadline_utc":DEADLINE.isoformat(),"source_unchanged":sha(a.source.read_bytes())==SOURCE_SHA and sha(a.receipt.read_bytes())==RECEIPT_SHA,"historical_first_publication":"UNKNOWN","source_value_rows_public":0,"target_weights_public":0,"outcome_reads":0,"economic_runs":0,"new_source_gets":0,"real_orders":0,"scope":"Exploratory target lock only, no economic evidence or formal qualification"}
 need(r["source_unchanged"],"SOURCE_CHANGED");rh=save(a.output/"receipt.json",r);print(json.dumps({"status":r["status"],"receipt_sha256":rh}))
if __name__=="__main__":
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest="mode",required=True)
 q=sub.add_parser("selftest");q.add_argument("--output",type=Path,required=True)
 q=sub.add_parser("actual")
 for k in ("source","receipt","output"):q.add_argument("--"+k,type=Path,required=True)
 a=p.parse_args();selftest(a.output) if a.mode=="selftest" else actual(a)
