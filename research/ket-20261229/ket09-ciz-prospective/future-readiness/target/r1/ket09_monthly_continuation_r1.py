"""KET09 continuation of the fixed January compiler; target lock only.
Actual January lock is immutable. Months Feb-Dec require complete prior chain.
No source acquisition, outcome read, economic scoring, DB/Worker or trading.
"""
import argparse,csv,datetime as dt,hashlib,io,json,math,os,re,stat,zipfile,copy
from decimal import Decimal
from pathlib import Path
from df_fr_runtime import faber_kernel as K,contract as C
PROTOCOL_COMMIT="c067a94e545998b633b2105041066ae6e92a3633"
PROTOCOL_BLOB="ef09b2d83846d3964e2240467370bcb94ab1e585"
PROTOCOL_SHA="264df39e32bc244d863a824fb5ab31ed3c50ea3236c038cde3e95fda5613ec74"
JAN_COMPILER_SHA="977e5e0761d8fdbd6b4717b6678ccfc2b68e1ee02f12aee0555a62ecdee005a3"
KERNEL_SHA="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697"
JAN_LOCK_SHA="19fd72f678a851c904f288c8db70c6b5fee807c18a2dadbe15e4d525d20da03e"
JAN_RECEIPT_SHA="2a6a3f9abd3708a11eae5cfe4dc6055642bff0975e58300fd46409daf6c99faa"
SOURCE_URL="https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/10_Industry_Portfolios_CSV.zip"
NAMES=["nodur","durbl","manuf","enrgy","hitec","telcm","shops","hlth","utils","other"]
SEED="DF-FR-KET09-CIZ-RANK-BLIND-2027-V1"
MARKER=re.compile(r"average\s+value\s+weighted\s+returns\s*[-\u2013]+\s*monthly",re.I)
JAN=202701;MONTHS=list(range(202701,202713));PREREG=dt.datetime(2026,12,28,17,46,tzinfo=dt.timezone.utc)
def need(x,r):
 if not x:raise ValueError(r)
def sha(b):return hashlib.sha256(b).hexdigest()
def hex64(x):return type(x) is str and re.fullmatch("[a-f0-9]{64}",x) is not None
def now():return dt.datetime.now(dt.timezone.utc)
def utc(x):
 need(type(x) is str,"UTC_TIME")
 t=dt.datetime.fromisoformat(x.replace("Z","+00:00"));need(t.tzinfo is not None,"UTC_ZONE");return t.astimezone(dt.timezone.utc)
def shift(m,n):
 need(type(m) is int and 1<=m%100<=12,"MONTH_LABEL")
 y,z=divmod(m//100*12+(m%100-1)+n,12);return y*100+z+1
def grid(m):
 need(type(m) is int and m in MONTHS,"OUTSIDE_2027_PROTOCOL")
 cutoff=shift(m,-3);return [shift(cutoff,k) for k in range(-11,1)],cutoff,shift(m,-2)
def deadline(m):
 grid(m);return dt.datetime(m//100,m%100,1,tzinfo=dt.timezone.utc)
def pin():
 need(sha(Path(K.__file__).read_bytes())==KERNEL_SHA,"KERNEL_PIN")
def private_read(p,h,limit,size=None):
 need(hex64(h),"HASH_PIN")
 st=p.lstat();need(stat.S_ISREG(st.st_mode) and st.st_mode&0o077==0 and 0<st.st_size<=limit and (size is None or st.st_size==size),"PRIVATE_FILE_MODE_SIZE")
 b=p.read_bytes();need(sha(b)==h,"PRIVATE_FILE_PIN");return b
def save(p,x):
 b=C.canonical(x);fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0),0o600)
 with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 need(p.read_bytes()==b,"LOCK_READBACK");return sha(b)
def decode(b):
 # Reject duplicate keys and nonfinite constants rather than ambiguous provenance.
 def pairs(ps):
  out={}
  for k,v in ps:need(k not in out,"DUPLICATE_JSON_KEY");out[k]=v
  return out
 def bad(_):raise ValueError("NONFINITE_JSON")
 return json.loads(b,object_pairs_hook=pairs,parse_constant=bad)
def features(raw,m):
 wanted,cutoff,_=grid(m);rows={};marker=False;header=False;last=0
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  infos=z.infolist();need(len(infos)==1 and not infos[0].is_dir() and infos[0].filename.lower().endswith(".csv") and infos[0].file_size<=10000000,"ZIP_STRUCTURE")
  with z.open(infos[0],"r") as member,io.TextIOWrapper(member,encoding="utf-8-sig",errors="strict",newline="") as lines:
   for line in lines:
    if not marker:
     if MARKER.fullmatch(line.strip()):marker=True
     continue
    if header:
     m0=line.split(",",1)[0].strip()
     if re.fullmatch(r"\d{6}",m0):
      d=int(m0);need(1<=d%100<=12 and d>last,"MONTH_ORDER");last=d
      if d>cutoff:break # no later value parsed
      if d<wanted[0]:continue
      v=[q.strip() for q in next(csv.reader([line]))];need(len(v)==11 and v[0]==m0,"FEATURE_ROW_WIDTH")
      rr=[]
      for x in v[1:]:
       x=Decimal(x);need(x.is_finite() and x not in (Decimal("-99.99"),Decimal("-999")) and x>-100,"FEATURE_MISSING_OR_DOMAIN")
       r=float(x/100);need(math.isfinite(r),"FEATURE_RETURN_FLOAT");rr.append(r)
      need(d in wanted,"FEATURE_DATE");rows[d]=rr
     elif last:break
     elif line.strip():raise ValueError("MONTHLY_TABLE_START")
    else:
     v=[x.strip() for x in next(csv.reader([line]))]
     if len(v)==11 and not v[0] and [x.lower() for x in v[1:]]==NAMES:header=True
     elif line.strip():raise ValueError("INDUSTRY_HEADER")
 need(marker and header and list(rows)==wanted,"EXACT_12_FEATURE_MONTHS");return rows
def neutral_rank(m):
 grid(m);return sorted(range(10),key=lambda j:(sha(f"{SEED}|{m:06d}|{j}".encode("utf8")),j))
def encode(selected):
 need(len(selected)==3,"TOP3");return ["1/3" if j in selected else "0/1" for j in range(10)]
def valid_state(x):
 return type(x) is list and len(x)==3 and all(type(j) is int and 0<=j<10 for j in x) and x==sorted(set(x))
def expected_hold(rank,previous):
 # Independent literal top5 keep and rank-ordered fill, no K.policy call.
 kept=set(previous).intersection(rank[:5])
 for j in rank:
  if len(kept)==3:break
  kept.add(j)
 return sorted(kept)
def validate_targetset(t,m,previous):
 need(type(t) is dict and set(t)=={"ranks","states","target_weights"} and set(t["ranks"])=={"K","N"} and set(t["states"])=={"K_hold5","N_hold5"} and set(t["target_weights"])=={"K_strict","K_hold5","N_strict","N_hold5","EW"},"TARGETSET")
 ranks=t["ranks"];states=t["states"];weights=t["target_weights"]
 need(all(type(r) is list and len(r)==10 and all(type(x) is int for x in r) and sorted(r)==list(range(10)) for r in ranks.values()) and ranks["N"]==neutral_rank(m),"RANK_IDENTITY")
 for arm in ("K","N"):
  key=arm+"_hold5";prior=[] if previous is None else previous[key]
  need(valid_state(states[key]) and states[key]==expected_hold(ranks[arm],prior),"HOLD5_CHAIN_STATE")
  need(weights[arm+"_strict"]==encode(set(ranks[arm][:3])) and weights[key]==encode(set(states[key])),"TARGET_WEIGHT_IDENTITY")
 need(weights["EW"]==["1/10"]*10,"EW_IDENTITY")
 return states
def rank_targets(rows,m,previous):
 pin();wanted,_,sentinel=grid(m)
 need(list(rows)==wanted and all(len(v)==10 and all(type(x) is float and math.isfinite(x) for x in v) for v in rows.values()),"FEATURE_GRID")
 need((m==JAN and previous is None) or (m!=JAN and type(previous) is dict and set(previous)=={"K_hold5","N_hold5"} and all(valid_state(x) for x in previous.values())),"PREVIOUS_HOLD5_REQUIRED")
 # Same original Faber score semantics. Sentinel is next observation label,
 # separate from effective target month; no post-cutoff return is present.
 prefix={**rows,sentinel:None};score=K.scores(prefix,sentinel,"combo");need(len(score)==10 and all(math.isfinite(x) for x in score),"SCORE_DOMAIN")
 rank=sorted(range(10),key=lambda j:(-score[j],j));neutral=neutral_rank(m)
 ks={j for j,w in enumerate(K.weights(score,3)) if w>0};ns=set(neutral[:3])
 kh=K.policy(rank,set() if previous is None else set(previous["K_hold5"]));nh=K.policy(neutral,set() if previous is None else set(previous["N_hold5"]))
 need(ks==set(rank[:3]),"STRICT_MEMBERSHIP")
 t={"ranks":{"K":rank,"N":neutral},"states":{"K_hold5":sorted(kh),"N_hold5":sorted(nh)},"target_weights":{"K_strict":encode(ks),"K_hold5":encode(kh),"N_strict":encode(ns),"N_hold5":encode(nh),"EW":["1/10"]*10}}
 validate_targetset(t,m,previous);return t
def source_receipt(r,m,clock):
 _,cutoff,_=grid(m)
 need(type(r) is dict and r.get("url")==SOURCE_URL and hex64(r.get("raw_sha256")) and type(r.get("bytes")) is int and 0<r["bytes"]<=10000000 and r.get("protocol_sha256")==PROTOCOL_SHA and r.get("protocol_commit")==PROTOCOL_COMMIT and r.get("protocol_blob")==PROTOCOL_BLOB,"ACQUISITION_ID")
 need(r.get("status")=="PASS_LOCAL_SOURCE_METADATA_ONLY" and r.get("attempted")==1 and r.get("http_status")==200 and r.get("target_locks")==0 and r.get("score_calls")==0 and r.get("market_rows_output")==0 and r.get("raw_mode")=="0600","ACQUISITION_SCOPE")
 need(type(r.get("latest_month")) is int and 1<=r["latest_month"]%100<=12 and r["latest_month"]>=cutoff and [x.lower() for x in r.get("columns",[])]==NAMES and r.get("section")=="Average Value Weighted Returns -- Monthly" and r.get("ciz_identity")=="OFFICIAL_CURRENT_AUTHOR_URL_AND_2025_RELEASE_DECLARATION","ACQUISITION_FEATURES")
 need(r.get("phase")=="TARGET" and type(r.get("target_month")) is int and r["target_month"]==m and type(r.get("required_cutoff_month")) is int and r["required_cutoff_month"]==cutoff and r.get("fixed_feature_window_available_labels") is True and r.get("unit")=="PERCENT_MONTHLY_SIMPLE_TOTAL_RETURN_AUTHOR_CONTRACT_NOT_VALUE_PARSED","ACQUISITION_TARGET_PHASE_OR_WINDOW")
 need(hex64(r.get("prior_terms_html_sha256")) and type(r.get("terms")) is str and bool(r["terms"].strip()) and hex64(r.get("source_code_sha256")) and hex64(r.get("terms_recheck_sha256")) and r.get("initial_terms_html_sha256")=="94625eb857a0615be01c91a9e96e09be748130b0845e3d28a2640335299947c0","ACQUISITION_TERMS_EVIDENCE")
 need(type(r.get("received_utc")) is str and r["received_utc"].endswith("Z") and type(r.get("terms_recheck_received_utc")) is str and r["terms_recheck_received_utc"].endswith("Z"),"ACQUISITION_UTC_FORMAT")
 received=utc(r["received_utc"]);checked=utc(r["terms_recheck_received_utc"])
 need(checked<=received and checked.date()==received.date(),"ACQUISITION_TERMS_CLOCK")
 prev=shift(m,-1);first_prev=dt.datetime(prev//100,prev%100,1,tzinfo=dt.timezone.utc)
 need(PREREG<=received<=clock<deadline(m) and first_prev<=received and r["latest_month"]<received.year*100+received.month,"ACQUISITION_OR_LOCK_TIME")
 # Trusted caller supplies independently fixed receipt pin. Receipt fields
 # identify bytes/terms evidence, not authenticity against a hostile local host.
 return {"url":SOURCE_URL,"source_sha256":r["raw_sha256"],"source_bytes":r["bytes"],"actual_acquisition_utc":received.isoformat(),"dataset":"CURRENT_CIZ_10_INDUSTRY_MONTHLY_AVERAGE_VALUE_WEIGHTED_TOTAL_RETURN","source_release_time":"UNKNOWN"}
def check_chain(m,entries,clock,jan_lock_pin=JAN_LOCK_SHA,jan_receipt_pin=JAN_RECEIPT_SHA):
 grid(m);need(len(entries)==m-JAN,"MISSING_OR_EXTRA_PRIOR_LOCK")
 prev=None;last=None
 for want,e in zip(MONTHS,entries):
  need(type(e) is tuple and len(e)==4,"CHAIN_ENTRY")
  lb,rb,lh,rh=e;need(sha(lb)==lh and sha(rb)==rh,"PRIOR_PIN")
  if want==JAN:need(lh==jan_lock_pin and rh==jan_receipt_pin,"JAN_ANCHOR")
  l=decode(lb);r=decode(rb);wanted,cutoff,sentinel=grid(want)
  need(C.canonical(l)==lb and C.canonical(r)==rb,"PRIOR_CANONICAL")
  need(l.get("schema")==("DF_FR_KET09_JAN_TARGET_LOCK_V1" if want==JAN else "DF_FR_KET09_MONTH_TARGET_LOCK_V2") and l.get("target_month")==want and r.get("target_month")==want and l.get("protocol_sha256")==PROTOCOL_SHA and r.get("protocol_sha256")==PROTOCOL_SHA and l.get("protocol_commit")==PROTOCOL_COMMIT and r.get("protocol_commit")==PROTOCOL_COMMIT and l.get("kernel_sha256")==KERNEL_SHA and r.get("kernel_sha256")==KERNEL_SHA and r.get("target_lock_sha256")==lh,"PRIOR_MONTH_PROTOCOL")
  need(l.get("feature_months")==wanted and l.get("feature_cutoff")==cutoff and l.get("score_sentinel_observation_label")==sentinel and l.get("decision_eligible") is False and l.get("real_execution_authorized") is False,"PRIOR_FEATURE_GRID")
  need(r.get("status")==("LOCKED_JAN2027_EXPLORATORY_TARGETS_ONLY" if want==JAN else "LOCKED_MONTH2027_EXPLORATORY_TARGETS_ONLY") and r.get("source_unchanged") is True and r.get("outcome_reads")==0 and r.get("economic_runs")==0 and r.get("real_orders")==0,"PRIOR_LOCK_SCOPE")
  need(l.get("source")==r.get("source") and hex64(l["source"].get("source_sha256")) and hex64(l["source"].get("receipt_sha256")) and l["source"].get("source_release_time")=="UNKNOWN","PRIOR_SOURCE")
  acquired=utc(l["source"]["actual_acquisition_utc"]);started=utc(l["target_lock_started_utc"]);finished=utc(r["actual_lock_finished_utc"])
  need(utc(r["actual_lock_started_utc"])==started and PREREG<=acquired<=started<=finished<deadline(want) and finished<clock and (last is None or utc(last["finished_utc"])<=started),"PRIOR_LOCK_TIME")
  if want!=JAN:need(l.get("previous_lock")==r.get("previous_lock")=={"month":want-1,"lock_sha256":last["lock_sha256"],"receipt_sha256":last["receipt_sha256"]},"PRIOR_CHAIN_LINK")
  prev=validate_targetset(l["targets"],want,prev)
  last={"month":want,"lock_sha256":lh,"receipt_sha256":rh,"finished_utc":finished.isoformat()}
 return prev,last
def synthetic_zip(lines):
 b=io.BytesIO()
 with zipfile.ZipFile(b,"w",compression=zipfile.ZIP_DEFLATED) as z:z.writestr("fixture.csv","\n".join(lines)+"\n")
 return b.getvalue()
def selftest(out):
 os.umask(0o077);out.mkdir(mode=0o700,exist_ok=False);checks=[]
 def ck(k,v):need(v,k);checks.append(k)
 def refuse(fn):
  try:fn()
  except (ValueError,KeyError,TypeError,ArithmeticError):return True
  return False
 m=202702;wanted,cutoff,sentinel=grid(m)
 ck("FEB_DERIVED_GRID",wanted==[202512]+list(range(202601,202612)) and cutoff==202611 and sentinel==202612)
 ck("DEC_DERIVED_GRID",grid(202712)[1:]==(202709,202710))
 ck("JAN_GRID_IDENTICAL",grid(JAN)==([202511,202512]+list(range(202601,202611)),202610,202611))
 ck("OUTSIDE_PROTOCOL_REFUSES",refuse(lambda:grid(202801)) and refuse(lambda:grid(202612)))
 lines=["Synthetic fixture","Average Value Weighted Returns -- Monthly",","+",".join(NAMES)]
 lines += [str(d)+","+",".join(str(j) for j in range(10)) for d in wanted]
 lines += ["202612,UNPARSEABLE_LATER_VALUES_NOT_READ"]
 raw=synthetic_zip(lines);rows=features(raw,m)
 ck("FEB_EXACT_CUTOFF_AND_UNPARSED_FUTURE",list(rows)==wanted and rows[wanted[0]][9]==.09)
 # Synthetic January targets (no actual Jan read), K non-neutral rank
 # deliberately different; N uses same fixed predetermined blind permutation.
 jan_rank=[5,7,8,9,6,4,3,2,1,0];nr=neutral_rank(JAN);prev={"K_hold5":sorted(jan_rank[:3]),"N_hold5":sorted(nr[:3])}
 jt={"ranks":{"K":jan_rank,"N":nr},"states":prev,"target_weights":{"K_strict":encode(set(jan_rank[:3])),"K_hold5":encode(set(jan_rank[:3])),"N_strict":encode(set(nr[:3])),"N_hold5":encode(set(nr[:3])),"EW":["1/10"]*10}}
 acq="2026-12-28T18:00:00+00:00";start="2026-12-29T00:00:00+00:00";finish="2026-12-29T00:00:01+00:00"
 fake_source={"source_sha256":"1"*64,"receipt_sha256":"2"*64,"source_release_time":"UNKNOWN","actual_acquisition_utc":acq}
 l={"schema":"DF_FR_KET09_JAN_TARGET_LOCK_V1","target_month":JAN,"protocol_sha256":PROTOCOL_SHA,"protocol_commit":PROTOCOL_COMMIT,"kernel_sha256":KERNEL_SHA,"feature_months":grid(JAN)[0],"feature_cutoff":202610,"score_sentinel_observation_label":202611,"decision_eligible":False,"real_execution_authorized":False,"target_lock_started_utc":start,"source":fake_source,"targets":jt}
 lb=C.canonical(l);lh=sha(lb)
 r={"target_month":JAN,"protocol_sha256":PROTOCOL_SHA,"protocol_commit":PROTOCOL_COMMIT,"kernel_sha256":KERNEL_SHA,"target_lock_sha256":lh,"status":"LOCKED_JAN2027_EXPLORATORY_TARGETS_ONLY","source_unchanged":True,"outcome_reads":0,"economic_runs":0,"real_orders":0,"source":fake_source,"actual_lock_started_utc":start,"actual_lock_finished_utc":finish}
 rb=C.canonical(r);rh=sha(rb);entries=[(lb,rb,lh,rh)];clock=dt.datetime(2027,1,27,tzinfo=dt.timezone.utc)
 prior,last=check_chain(m,entries,clock,lh,rh);ck("SYNTHETIC_JAN_CHAIN",prior==prev and last["month"]==JAN)
 t=rank_targets(rows,m,prior)
 ck("FEB_K_PRIOR_STATE_RETAINED",t["states"]["K_hold5"]==[5,7,8] and t["target_weights"]["K_hold5"]!=t["target_weights"]["K_strict"])
 ck("FEB_N_INDEPENDENT_PRIOR",t["states"]["N_hold5"]==expected_hold(neutral_rank(m),prev["N_hold5"]) and t["ranks"]["N"]==neutral_rank(m))
 # In-memory synthetic February pair checks next-month chain linkage;
 # no file or actual February target is created.
 fsource={**fake_source,"actual_acquisition_utc":"2027-01-26T00:00:00+00:00"}
 fs="2027-01-27T00:00:00+00:00";ff="2027-01-27T00:00:01+00:00"
 fl={**l,"schema":"DF_FR_KET09_MONTH_TARGET_LOCK_V2","target_month":m,"feature_months":wanted,"feature_cutoff":cutoff,"score_sentinel_observation_label":sentinel,"target_lock_started_utc":fs,"source":fsource,"targets":t,"previous_lock":{"month":JAN,"lock_sha256":lh,"receipt_sha256":rh}}
 flb=C.canonical(fl);flh=sha(flb)
 fr={**r,"target_month":m,"target_lock_sha256":flh,"status":"LOCKED_MONTH2027_EXPLORATORY_TARGETS_ONLY","source":fsource,"previous_lock":fl["previous_lock"],"actual_lock_started_utc":fs,"actual_lock_finished_utc":ff}
 frb=C.canonical(fr);frh=sha(frb);mc=dt.datetime(2027,2,27,tzinfo=dt.timezone.utc)
 ck("MARCH_SYNTHETIC_CHAIN_CONTINUITY",check_chain(202703,entries+[(flb,frb,flh,frh)],mc,lh,rh)[0]==t["states"])
 badfl=copy.deepcopy(fl);badfl["previous_lock"]["receipt_sha256"]="0"*64;bb=C.canonical(badfl);badfr={**fr,"target_lock_sha256":sha(bb)};br=C.canonical(badfr)
 ck("BROKEN_CHAIN_LINK_REFUSES",refuse(lambda:check_chain(202703,entries+[(bb,br,sha(bb),sha(br))],mc,lh,rh)))
 ck("NO_RESET",refuse(lambda:rank_targets(rows,m,None)))
 ck("MISSING_PRIOR_REFUSED",refuse(lambda:check_chain(m,[],clock,lh,rh)))
 ck("WRONG_JAN_ANCHOR_REFUSED",refuse(lambda:check_chain(m,entries,clock,"0"*64,rh)))
 ck("WRONG_PRIOR_PIN_REFUSED",refuse(lambda:check_chain(m,[(lb,rb,"0"*64,rh)],clock,lh,rh)))
 b=copy.deepcopy(l);b["target_month"]=202702;bb=C.canonical(b);ck("WRONG_PRIOR_MONTH_REFUSED",refuse(lambda:check_chain(m,[(bb,rb,sha(bb),rh)],clock,sha(bb),rh)))
 r2=copy.deepcopy(r);r2["actual_lock_finished_utc"]="2027-01-02T00:00:00+00:00";br=C.canonical(r2);ck("RETRO_PRIOR_REFUSED",refuse(lambda:check_chain(m,[(lb,br,lh,sha(br))],clock,lh,sha(br))))
 # Artificial source receipt metadata used only in this test.
 a={"url":SOURCE_URL,"raw_sha256":sha(raw),"bytes":len(raw),"protocol_sha256":PROTOCOL_SHA,"protocol_commit":PROTOCOL_COMMIT,"protocol_blob":PROTOCOL_BLOB,"status":"PASS_LOCAL_SOURCE_METADATA_ONLY","attempted":1,"http_status":200,"target_locks":0,"score_calls":0,"market_rows_output":0,"raw_mode":"0600","latest_month":202612,"columns":NAMES,"section":"Average Value Weighted Returns -- Monthly","ciz_identity":"OFFICIAL_CURRENT_AUTHOR_URL_AND_2025_RELEASE_DECLARATION","prior_terms_html_sha256":"3"*64,"terms":"synthetic test only","source_code_sha256":"4"*64,"received_utc":"2027-01-26T00:00:00Z","phase":"TARGET","target_month":202702,"required_cutoff_month":202611,"fixed_feature_window_available_labels":True,"unit":"PERCENT_MONTHLY_SIMPLE_TOTAL_RETURN_AUTHOR_CONTRACT_NOT_VALUE_PARSED","terms_recheck_sha256":"5"*64,"terms_recheck_received_utc":"2027-01-26T00:00:00Z","initial_terms_html_sha256":"94625eb857a0615be01c91a9e96e09be748130b0845e3d28a2640335299947c0"}
 ck("SOURCE_METADATA_ACCEPTS_LATER_LABEL_NOT_VALUE",source_receipt(a,m,clock)["source_sha256"]==sha(raw))
 b=copy.deepcopy(a);b["received_utc"]="2027-01-28T00:00:00+00:00";ck("FUTURE_ACQUISITION_REFUSES",refuse(lambda:source_receipt(b,m,clock)))
 b=copy.deepcopy(a);b["received_utc"]="UNKNOWN";ck("UNKNOWN_TIME_REFUSES",refuse(lambda:source_receipt(b,m,clock)))
 b=copy.deepcopy(a);b["latest_month"]=202610;ck("MISSING_CUTOFF_REFUSES",refuse(lambda:source_receipt(b,m,clock)))
 b=copy.deepcopy(a);b["url"]="https://example.invalid";ck("WRONG_SOURCE_REFUSES",refuse(lambda:source_receipt(b,m,clock)))
 ck("LATE_LOCK_REFUSES",refuse(lambda:source_receipt(a,m,deadline(m))))
 b=copy.deepcopy(prev);b["K_hold5"]=[1,1,2];ck("MALFORMED_PRIOR_STATE_REFUSES",refuse(lambda:rank_targets(rows,m,b)))
 result={"status":"PASS_SYNTHETIC_FEB_CONTINUATION_CONTROLS","check_count":len(checks),"checks":checks,"protocol_sha256":PROTOCOL_SHA,"jan_compiler_sha256":JAN_COMPILER_SHA,"kernel_sha256":KERNEL_SHA,"actual_source_reads":0,"actual_prior_lock_reads":0,"actual_feb_target_locks":0,"economic_runs":0,"real_orders":0}
 h=save(out/"receipt.json",result);print(json.dumps({"status":result["status"],"checks":len(checks),"receipt_sha256":h}))
def actual(a):
 pin();m=a.month;wanted,cutoff,sentinel=grid(m);need(m!=JAN,"JAN_ALREADY_LOCKED");need(not a.output.exists(),"TARGET_LOCK_EXISTS")
 clock=now();need(clock<deadline(m),"TARGET_LOCK_DEADLINE")
 # All immutable prior pairs pinned by trusted prior-archive metadata, not
 # auto-discovered mutable files. January anchor embedded in compiler.
 need(len(a.prior_lock)==len(a.prior_receipt)==len(a.prior_lock_sha)==len(a.prior_receipt_sha),"PRIOR_ARGS")
 entries=[]
 for lp,rp,lh,rh in zip(a.prior_lock,a.prior_receipt,a.prior_lock_sha,a.prior_receipt_sha):
  entries.append((private_read(lp,lh,65536),private_read(rp,rh,65536),lh,rh))
 previous,last=check_chain(m,entries,clock);need(last is not None,"PRIOR_CHAIN")
 rb=private_read(a.receipt,a.receipt_sha256,65536);r=decode(rb);source=source_receipt(r,m,clock);source["receipt_sha256"]=a.receipt_sha256
 raw=private_read(a.source,source["source_sha256"],10000000,source["source_bytes"]);rows=features(raw,m);targets=rank_targets(rows,m,previous)
 os.umask(0o077);a.output.mkdir(mode=0o700,exist_ok=False)
 start=now();need(utc(source["actual_acquisition_utc"])<=start<deadline(m),"LATE_TARGET_LOCK")
 link={k:last[k] for k in ("month","lock_sha256","receipt_sha256")}
 lock={"schema":"DF_FR_KET09_MONTH_TARGET_LOCK_V2","protocol_commit":PROTOCOL_COMMIT,"protocol_blob":PROTOCOL_BLOB,"protocol_sha256":PROTOCOL_SHA,"compiler_sha256":sha(Path(__file__).read_bytes()),"kernel_sha256":KERNEL_SHA,"source":source,"target_month":m,"feature_months":wanted,"feature_cutoff":cutoff,"score_sentinel_observation_label":sentinel,"target_lock_started_utc":start.isoformat(),"deadline_utc":deadline(m).isoformat(),"availability":"Actual vintage received before lock; per-row first publication UNKNOWN","rank_rule":"combo prior 1/3/6/9/12 compound windows","neutral_seed":SEED,"previous_lock":link,"targets":targets,"decision_eligible":False,"real_execution_authorized":False}
 h=save(a.output/"month-targets-private.json",lock);finished=now();need(finished<deadline(m),"LOCK_COMPLETED_LATE_HOLD")
 result={"status":"LOCKED_MONTH2027_EXPLORATORY_TARGETS_ONLY","protocol_commit":PROTOCOL_COMMIT,"protocol_blob":PROTOCOL_BLOB,"protocol_sha256":PROTOCOL_SHA,"compiler_sha256":lock["compiler_sha256"],"kernel_sha256":KERNEL_SHA,"source":source,"target_month":m,"feature_cutoff":cutoff,"score_sentinel_observation_label":sentinel,"feature_month_count":12,"risk_sleeves":10,"policy_slots":{"K":2,"N":2,"EW_reference":1},"previous_lock":link,"target_lock_sha256":h,"private_lock_bytes":(a.output/"month-targets-private.json").stat().st_size,"actual_lock_started_utc":start.isoformat(),"actual_lock_finished_utc":finished.isoformat(),"deadline_utc":deadline(m).isoformat(),"source_unchanged":sha(a.source.read_bytes())==source["source_sha256"] and sha(a.receipt.read_bytes())==a.receipt_sha256,"historical_first_publication":"UNKNOWN","source_value_rows_public":0,"target_weights_public":0,"outcome_reads":0,"economic_runs":0,"new_source_gets":0,"real_orders":0,"scope":"Exploratory target lock only, no economic evidence or formal qualification"}
 need(result["source_unchanged"],"SOURCE_CHANGED");rh=save(a.output/"receipt.json",result);print(json.dumps({"status":result["status"],"receipt_sha256":rh}))
if __name__=="__main__":
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest="mode",required=True)
 q=sub.add_parser("selftest");q.add_argument("--output",type=Path,required=True)
 q=sub.add_parser("actual");q.add_argument("--month",type=int,required=True)
 for k in ("source","receipt","output"):q.add_argument("--"+k,type=Path,required=True)
 q.add_argument("--receipt-sha256",required=True)
 for k in ("prior-lock","prior-receipt"):q.add_argument("--"+k,type=Path,action="append",default=[])
 for k in ("prior-lock-sha","prior-receipt-sha"):q.add_argument("--"+k,action="append",default=[])
 a=p.parse_args();selftest(a.output) if a.mode=="selftest" else actual(a)
