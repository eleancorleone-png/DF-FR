"""KET09 outcome lock and economics for an already authorized local capture ledger.
No network, target compilation, Worker, database, orders or private output transport.
Real caller must independently pin a COMPLETE ordered capture history; this does not attest omissions.
"""
import csv,datetime as dt,hashlib,io,json,math,re,zipfile
from fractions import Fraction
from decimal import Decimal
from pathlib import Path
from df_fr_runtime import faber_kernel as K
PROTOCOL_COMMIT="c067a94e545998b633b2105041066ae6e92a3633"
PROTOCOL_BLOB="ef09b2d83846d3964e2240467370bcb94ab1e585"
PROTOCOL_SHA="264df39e32bc244d863a824fb5ab31ed3c50ea3236c038cde3e95fda5613ec74"
KERNEL_SHA="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697"
JAN_LOCK="19fd72f678a851c904f288c8db70c6b5fee807c18a2dadbe15e4d525d20da03e"
JAN_RECEIPT="2a6a3f9abd3708a11eae5cfe4dc6055642bff0975e58300fd46409daf6c99faa"
JAN_COMPILER="977e5e0761d8fdbd6b4717b6678ccfc2b68e1ee02f12aee0555a62ecdee005a3"
NEXT_COMPILER="074ff33ec5e8e6f3a09d38ba24f0486d43f53315405f55c97d48d9646a0c9436"
URL="https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/10_Industry_Portfolios_CSV.zip"
DATASET="CURRENT_CIZ_10_INDUSTRY_MONTHLY_AVERAGE_VALUE_WEIGHTED_TOTAL_RETURN"
NAMES=["nodur","durbl","manuf","enrgy","hitec","telcm","shops","hlth","utils","other"]
ARMS=("K_strict","K_hold5","N_strict","N_hold5","EW")
COSTS=(0,10,25,50)
MONTHS=tuple(range(202701,202713))
MARKER=re.compile(r"average\s+value\s+weighted\s+returns\s*[-\u2013]+\s*monthly",re.I)
class Hold(ValueError):pass
def need(ok,reason):
 if not ok:raise Hold(reason)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def strict_json(b):
 def pairs(rows):
  d={}
  for k,v in rows:
   need(k not in d,"DUPLICATE_JSON_KEY");d[k]=v
  return d
 return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(Hold("NONFINITE_JSON")))
def checked(b,h):
 need(type(b) is bytes and sha(b)==h,"ARTIFACT_PIN");return strict_json(b)
def utc(s):
 need(type(s) is str,"CLOCK_TYPE");t=dt.datetime.fromisoformat(s.replace("Z","+00:00"))
 need(t.tzinfo is not None,"CLOCK_ZONE");return t.astimezone(dt.timezone.utc)
def shift(m,n):
 y,a=divmod(m,100);need(1<=a<=12,"MONTH");y,z=divmod(y*12+a-1+n,12);return y*100+z+1
def start(m):
 y,a=divmod(m,100);return dt.datetime(y,a,1,tzinfo=dt.timezone.utc)
def pin_kernel():
 need(sha(Path(K.__file__).read_bytes())==KERNEL_SHA,"KERNEL_PIN")
def parse_row(raw,month):
 """Read only fixed value-weighted monthly return table and requested row.
 Later date labels stop parsing before converting any value field.
 """
 marker=header=False;last=0;hit=None
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  infos=z.infolist()
  need(len(infos)==1 and not infos[0].is_dir() and infos[0].filename.lower().endswith(".csv") and infos[0].file_size<=10000000,"ZIP_STRUCTURE")
  with z.open(infos[0]) as member,io.TextIOWrapper(member,encoding="utf-8-sig",errors="strict",newline="") as lines:
   for line in lines:
    if not marker:
     if MARKER.fullmatch(line.strip()):marker=True
     continue
    if not header:
     v=[x.strip() for x in next(csv.reader([line]))]
     if len(v)==11 and not v[0] and [x.lower() for x in v[1:]]==NAMES:header=True
     elif line.strip():raise Hold("INDUSTRY_HEADER")
     continue
    label=line.split(",",1)[0].strip()
    if not re.fullmatch(r"\d{6}",label):
     if last:break
     if line.strip():raise Hold("MONTHLY_TABLE_START")
     continue
    m=int(label);need(1<=m%100<=12 and m>last,"MONTH_ORDER");last=m
    if m>month:break
    if m!=month:continue
    v=[x.strip() for x in next(csv.reader([line]))]
    need(len(v)==11 and v[0]==label,"OUTCOME_ROW_WIDTH")
    rr=[]
    for x in v[1:]:
     d=Decimal(x)
     need(d.is_finite() and d not in (Decimal("-99.99"),Decimal("-999")) and d>-100,"OUTCOME_MISSING_OR_DOMAIN")
     n=float(d/100);need(math.isfinite(n) and n>-1,"OUTCOME_RETURN_DOMAIN");rr.append(n)
    hit=rr
 need(marker and header and hit is not None,"OUTCOME_MONTH_MISSING")
 return hit
def target_packet(month,lock_bytes,lock_sha,receipt_bytes,receipt_sha,previous,synthetic=False):
 """Input immutable exact local lock/public receipt pair; no features or rank re-generation."""
 l=checked(lock_bytes,lock_sha);r=checked(receipt_bytes,receipt_sha)
 need(month in MONTHS and l["target_month"]==r["target_month"]==month,"TARGET_MONTH")
 schema="DF_FR_KET09_JAN_TARGET_LOCK_V1" if month==MONTHS[0] else "DF_FR_KET09_MONTH_TARGET_LOCK_V2"
 status="LOCKED_JAN2027_EXPLORATORY_TARGETS_ONLY" if month==MONTHS[0] else "LOCKED_MONTH2027_EXPLORATORY_TARGETS_ONLY"
 need(l["schema"]==schema and r["status"]==status and r["target_lock_sha256"]==lock_sha and r["private_lock_bytes"]==len(lock_bytes),"TARGET_LOCK_BINDING")
 for k,v in (("protocol_commit",PROTOCOL_COMMIT),("protocol_blob",PROTOCOL_BLOB),("protocol_sha256",PROTOCOL_SHA),("kernel_sha256",KERNEL_SHA)):
  need(l[k]==r[k]==v,"TARGET_PROTOCOL_PIN")
 compiler=JAN_COMPILER if month==MONTHS[0] else NEXT_COMPILER
 need(l["compiler_sha256"]==r["compiler_sha256"]==compiler,"TARGET_COMPILER_PIN")
 if not synthetic and month==MONTHS[0]:need(lock_sha==JAN_LOCK and receipt_sha==JAN_RECEIPT,"JAN_ACTUAL_ANCHOR")
 if month!=MONTHS[0]:need(previous is not None and l["previous_lock"]==r["previous_lock"]==previous,"TARGET_CHAIN")
 else:need(previous is None,"FIRST_TARGET_CHAIN")
 need(l["source"]==r["source"] and l["source"]["url"]==URL and l["source"]["dataset"]==DATASET,"TARGET_SOURCE_SCOPE")
 received=utc(l["source"]["actual_acquisition_utc"]);begin=utc(l["target_lock_started_utc"]);end=utc(r["actual_lock_finished_utc"])
 need(begin==utc(r["actual_lock_started_utc"]) and received<=begin<=end<start(month) and utc(l["deadline_utc"])==utc(r["deadline_utc"])==start(month),"TARGET_TIME")
 need(l["feature_cutoff"]==r["feature_cutoff"]==shift(month,-3) and l["score_sentinel_observation_label"]==r["score_sentinel_observation_label"]==shift(month,-2) and l["feature_months"]==[shift(month,j) for j in range(-14,-2)],"FEATURE_CLOCK")
 need(l["decision_eligible"] is False and l["real_execution_authorized"] is False and r["outcome_reads"]==r["economic_runs"]==r["real_orders"]==0,"TARGET_AUTHORITY")
 w=l["targets"]["target_weights"];need(set(w)==set(ARMS),"TARGET_ARMS")
 for arm,v in w.items():
  need(type(v) is list and len(v)==10,"TARGET_WIDTH")
  if arm=="EW":need(v==["1/10"]*10,"EW_TARGET")
  else:need(v.count("1/3")==3 and v.count("0/1")==7,"TOP3_TARGET")
 if month==MONTHS[0]:need(w["K_strict"]==w["K_hold5"] and w["N_strict"]==w["N_hold5"],"FIRST_POLICY_STATE")
 return {"month":month,"lock_sha256":lock_sha,"receipt_sha256":receipt_sha,"weights":w}
def first_outcome(target,acquisitions,as_of_utc,prior=None):
 """Acquisitions: complete caller-attested ordered local receipt+ZIP byte tuples
 (receipt_bytes, externally pinned receipt_sha256, zip_bytes). No source acquisition here.
 First eligible vintage never replaced; prior lock may be compared, not overwritten.
 Metadata-only checks use actual received UTC, not inferred publication.
 """
 month=target["month"];need(month in MONTHS,"OUTCOME_MONTH")
 asof=utc(as_of_utc);need(asof>=start(shift(month,1)),"OUTCOME_NOT_ENDED")
 found=None;last=None;later=[]
 for rb,pin,raw in acquisitions:
  r=checked(rb,pin);received=utc(r["received_utc"])
  need((last is None or received>last) and received<=asof,"ACQUISITION_ORDER_OR_FUTURE");last=received
  need(r["status"]=="PASS_LOCAL_SOURCE_METADATA_ONLY" and r["attempted"]==1 and r["http_status"]==200 and r["url"]==URL and r["protocol_sha256"]==PROTOCOL_SHA and r["protocol_commit"]==PROTOCOL_COMMIT and r["protocol_blob"]==PROTOCOL_BLOB,"ACQUISITION_SCOPE")
  need(r["ciz_identity"]=="OFFICIAL_CURRENT_AUTHOR_URL_AND_2025_RELEASE_DECLARATION" and r["section"]=="Average Value Weighted Returns -- Monthly" and [x.lower() for x in r["columns"]]==NAMES,"ACQUISITION_TABLE")
  need(type(raw) is bytes and len(raw)==r["bytes"] and sha(raw)==r["raw_sha256"],"OUTCOME_SOURCE_PIN")
  need(type(r.get("prior_terms_html_sha256")) is str and re.fullmatch(r"[0-9a-f]{64}",r["prior_terms_html_sha256"]) is not None,"TERMS_RECEIPT_MISSING")
  latest=r["latest_month"];need(type(latest) is int and 1<=latest%100<=12,"ACQUISITION_MONTH")
  if received<start(shift(month,1)):
   need(latest<month,"OUTCOME_BEFORE_END")
   continue
  if latest<month:continue
  if found is not None:
   later.append(pin);continue # no revision values read; separate diagnostic only
  found={"schema":"DF_FR_KET09_FIRST_OBSERVED_OUTCOME_PRIVATE_V1","protocol_sha256":PROTOCOL_SHA,
         "target_month":month,"target_lock_sha256":target["lock_sha256"],"target_receipt_sha256":target["receipt_sha256"],"source_sha256":r["raw_sha256"],"source_receipt_sha256":pin,
         "first_observed_utc":received.isoformat(),"return_type":"CIZ_MONTHLY_SIMPLE_TOTAL_RETURN_DECIMAL",
         "returns":parse_row(raw,month)}
 need(found is not None,"NO_ELIGIBLE_OUTCOME_YET")
 if prior is not None:need(found==prior,"FIRST_OUTCOME_REPLACEMENT_REFUSED")
 return found,{"month":month,"first_observed_lock_sha256":sha(canon(found)),
               "first_observed_receipt_sha256":found["source_receipt_sha256"],"later_receipts_not_scored":later,
               "publication_time":"UNKNOWN","scope":"FIRST_ELIGIBLE_IN_COMPLETE_CALLER_VERIFIED_CAPTURE_HISTORY"}
def _score_prefix(targets,outcomes):
 """Only contiguous Jan-start prefix with exact matched months, no reset or imputation."""
 n=len(targets);need(1<=n<=12 and len(outcomes)==n,"PREFIX_COUNT")
 need([x["month"] for x in targets]==list(MONTHS[:n])==[x["target_month"] for x in outcomes],"MISSING_OR_REORDERED_MONTH")
 wealth={a:{c:1. for c in COSTS} for a in ARMS}
 peak={a:{c:1. for c in COSTS} for a in ARMS}
 dd={a:{c:0. for c in COSTS} for a in ARMS}
 logs={a:{c:0. for c in COSTS} for a in ARMS}
 gross_logs={a:0. for a in ARMS};turn={a:0. for a in ARMS}
 prev={a:[0.]*10 for a in ARMS}
 for i,(t,o) in enumerate(zip(targets,outcomes)):
  need(o["schema"]=="DF_FR_KET09_FIRST_OBSERVED_OUTCOME_PRIVATE_V1" and o["protocol_sha256"]==PROTOCOL_SHA and o["return_type"]=="CIZ_MONTHLY_SIMPLE_TOTAL_RETURN_DECIMAL","OUTCOME_LOCK_SCOPE")
  need(utc(o["first_observed_utc"])>=start(shift(t["month"],1)) and o["target_lock_sha256"]==t["lock_sha256"] and o["target_receipt_sha256"]==t["receipt_sha256"],"OUTCOME_TIME_OR_TARGET_BINDING")
  rr=o["returns"];need(type(rr) is list and len(rr)==10 and all(type(x) is float and math.isfinite(x) and x>-1 for x in rr),"OUTCOME_VECTOR")
  for a in ARMS:
   w=[float(Fraction(x)) for x in t["weights"][a]]
   old=prev[a];gross,z,drift=K.step(w,old,rr,0.,i==0)
   if i==0:need(z==1.,"INITIAL_L1")
   prev[a]=drift;turn[a]+=z;gross_logs[a]+=math.log1p(gross)
   for c in COSTS:
    net,zz,ddrift=K.step(w,old,rr,c/10000,i==0)
    need(zz==z and ddrift==drift,"KERNEL_COST_PATH_INVARIANT")
    need(net>-1,"NET_DOMAIN")
    logs[a][c]+=math.log1p(net);wealth[a][c]*=1+net
    peak[a][c]=max(peak[a][c],wealth[a][c]);dd[a][c]=min(dd[a][c],wealth[a][c]/peak[a][c]-1)
 pairs={}
 for x,y in (("K_strict","N_strict"),("K_hold5","N_hold5")):
  pairs[x+"_minus_"+y]={str(c):{"net_log":logs[x][c]-logs[y][c],
     "gross_log":gross_logs[x]-gross_logs[y],"fee_log":logs[x][c]-logs[y][c]-gross_logs[x]+gross_logs[y],"L1":turn[x]-turn[y]} for c in COSTS}
 return {"status":"COMPLETE_12_MONTHS_EXPLORATORY" if n==12 else "CONTIGUOUS_PREFIX_DESCRIPTIVE_ONLY","months":n,
         "cost_bps":list(COSTS),"primary_cost_bp":25,
         "arms":{a:{"wealth":wealth[a],"max_drawdown":dd[a],"net_log":logs[a],"gross_log":gross_logs[a],"L1":turn[a]} for a in ARMS},
         "paired":pairs,"mechanism_mean_net_log":{str(c):sum(v[str(c)]["net_log"] for v in pairs.values())/2 for c in COSTS},
         "economic_scope":"AUTHOR_PORTFOLIO_LAYER_HYPOTHETICAL_COST_NOT_ACTUAL_EXECUTION","qualification":"NONE","renewal":False}
def _score_packets(target_packets,outcome_packets,synthetic):
 """Only for caller-verified immutable first-outcome lock bytes and matching target receipts.
 No public per-month output. Production call requires physical kernel pin and actual Jan anchor.
 """
 need(1<=len(target_packets)<=12 and len(outcome_packets)==len(target_packets),"PREFIX_COUNT")
 ts=[];os=[];prior=None
 for m,lb,lh,rb,rh in target_packets:
  t=target_packet(m,lb,lh,rb,rh,prior,synthetic);ts.append(t)
  prior={k:t[k] for k in ("month","lock_sha256","receipt_sha256")}
 for b,h in outcome_packets:os.append(checked(b,h))
 return _score_prefix(ts,os)

def score_verified_prefix(target_packets,outcome_packets):
 pin_kernel()
 return _score_packets(target_packets,outcome_packets,False)
