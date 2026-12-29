"""KET09 future receipt acquisition: parameterized Jan collector, public-safe.
Requires externally reviewed and pinned terms metadata; does not fetch terms,
schedule itself, score returns or authorize a future request.
"""
import argparse,datetime as dt,getpass,hashlib,io,json,os,pathlib,re,urllib.request,urllib.error,zipfile

URL="https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/10_Industry_Portfolios_CSV.zip"
LIBRARY="https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html"
COMMIT="c067a94e545998b633b2105041066ae6e92a3633"
PROTOCOL_BLOB="ef09b2d83846d3964e2240467370bcb94ab1e585"
PROTOCOL_SHA="264df39e32bc244d863a824fb5ab31ed3c50ea3236c038cde3e95fda5613ec74"
INITIAL_HTML_SHA="94625eb857a0615be01c91a9e96e09be748130b0845e3d28a2640335299947c0"
CAP=10_000_000
INNER_CAP=10_000_000
COLS=["NoDur","Durbl","Manuf","Enrgy","HiTec","Telcm","Shops","Hlth","Utils","Other"]
SECTION="Average Value Weighted Returns -- Monthly"
TERMS="Academic-style private local research; no raw redistribution; recheck before future acquisitions; attribution Eugene F. Fama and Kenneth R. French, Kenneth French Data Library, underlying CRSP"
UTC=dt.timezone.utc
def now():return dt.datetime.now(UTC)
def iso(t):return t.isoformat().replace("+00:00","Z")
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,reason):
    if not ok:raise ValueError(reason)
def hex64(x):return type(x) is str and re.fullmatch(r"[0-9a-f]{64}",x) is not None
def utc(s):
    need(type(s) is str and s.endswith("Z"),"UTC_REQUIRED")
    t=dt.datetime.fromisoformat(s[:-1]+"+00:00")
    need(t.tzinfo==UTC,"UTC_REQUIRED");return t
def ym(t):return t.year*100+t.month
def shift(m,k):
    need(type(m) is int and 1<=m%100<=12 and 1900<=m//100<=2200,"MONTH")
    n=m//100*12+m%100-1+k;y,z=divmod(n,12);return y*100+z+1
def first(m):return dt.datetime(m//100,m%100,1,tzinfo=UTC)
def timing(phase,target,t):
    need(t.tzinfo==UTC,"UTC_REQUIRED")
    if phase=="TARGET":
        need(type(target) is int and 202702<=target<=202712,"TARGET_SCOPE")
        need(first(shift(target,-1))<=t<first(target),"TARGET_CLOCK")
        return shift(target,-3)
    need(phase=="FINAL_CATCHUP" and target is None,"PHASE_SCOPE")
    need(t>=first(202712),"FINAL_CATCHUP_CLOCK")
    return 202712
def validate_protocol(prot):
    need(sha(prot)==PROTOCOL_SHA and hashlib.sha1(b"blob "+str(len(prot)).encode()+b"\x00"+prot).hexdigest()==PROTOCOL_BLOB,"PROTOCOL_PIN")
    q=json.loads(prot)
    need(q["source"]["exact_csv_zip"]==URL and q["source"]["official_html_qualification"]["sha256"]==INITIAL_HTML_SHA and q["source"]["terms"].startswith("Author permits academic-style") and q["cohort"]["target_months"].startswith("202701"),"PROTOCOL_INPUT")
def validate_terms(raw,pin,t):
    need(hex64(pin) and sha(raw)==pin,"TERMS_PIN")
    q=json.loads(raw)
    need(type(q) is dict and set(q)=={"schema","library_url","source_url","html_sha256","http_status","checked_utc","academic_private_use","no_redistribution","source_link_verified"},"TERMS_FIELDS")
    need(q["schema"]=="DF_FR_KET09_ACTUAL_TERMS_RECHECK_V1" and q["library_url"]==LIBRARY and q["source_url"]==URL and q["http_status"]==200 and hex64(q["html_sha256"]),"TERMS_SOURCE")
    need(q["academic_private_use"] is True and q["no_redistribution"] is True and q["source_link_verified"] is True,"TERMS_HOLD")
    checked=utc(q["checked_utc"])
    # Same actual UTC day; do not use a previous monthly check as if current.
    need(checked<=t and checked.date()==t.date(),"TERMS_CLOCK")
    return q
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def source_metadata(raw,phase,target,received):
    required=timing(phase,target,received)
    need(len(raw)<=CAP and raw.startswith(b"PK\x03\x04"),"ZIP_CONTRACT")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members=z.infolist()
        need(len(members)==1 and not members[0].is_dir() and members[0].file_size<=INNER_CAP,"ZIP_CONTRACT")
        item=members[0];name=item.filename
        need(name=="10_Industry_Portfolios.csv","ZIP_MEMBER")
        text=z.read(item).decode("ascii")
        member={"member_name":name,"member_bytes":item.file_size,"member_crc32":format(item.CRC,"08x")}
    lines=text.splitlines()
    markers=[i for i,l in enumerate(lines) if l.strip()==SECTION]
    need(len(markers)==1,"MONTHLY_SECTION")
    i=markers[0]+1
    while i<len(lines) and not lines[i].strip():i+=1
    need(i<len(lines) and [x.strip() for x in lines[i].split(",")]==[""]+COLS,"MONTHLY_HEADER")
    dates=[];i+=1
    while i<len(lines):
        line=lines[i];token=line.split(",",1)[0].strip()
        if not re.fullmatch(r"\d{6}",token):break
        d=int(token);need(1<=d%100<=12,"DATE")
        need(line.count(",")==10,"COLUMN_COUNT")
        dates.append(d);i+=1
    need(len(dates)>=12 and len(set(dates))==len(dates),"DATE_COUNT")
    need(all(shift(b,-1)==a for a,b in zip(dates,dates[1:])),"DATE_CONTIGUITY")
    need(dates[-1]<ym(received),"FUTURE_OR_INCOMPLETE_MONTH")
    # A good received source can mature an earlier target even if the next
    # planning cutoff has not arrived. Do not discard that first observed
    # vintage merely because it cannot create a new target.
    if phase=="TARGET":
        need(dates[-1]<target,"FUTURE_TARGET_IN_SOURCE")
        feature_ok=all(shift(required,-k) in dates for k in range(12))
    else:
        feature_ok=False
    final_complete=phase=="FINAL_CATCHUP" and all(m in dates for m in range(202701,202713))
    return {**member,"section":SECTION,"columns":COLS,"date_count":len(dates),"first_month":dates[0],"latest_month":dates[-1],"required_cutoff_month":required,"fixed_feature_window_available_labels":feature_ok,"final_cohort_coverage_complete":final_complete,"unit":"PERCENT_MONTHLY_SIMPLE_TOTAL_RETURN_AUTHOR_CONTRACT_NOT_VALUE_PARSED","ciz_identity":"OFFICIAL_CURRENT_AUTHOR_URL_AND_2025_RELEASE_DECLARATION"}

def preflight(phase,target,prot,terms_raw,terms_pin,t):
    validate_protocol(prot);required=timing(phase,target,t);q=validate_terms(terms_raw,terms_pin,t)
    return {"phase":phase,"target_month":target,"required_cutoff_month":required,"terms_recheck_sha256":terms_pin,"terms_recheck_received_utc":q["checked_utc"],"prior_terms_html_sha256":q["html_sha256"],"initial_terms_html_sha256":INITIAL_HTML_SHA,"terms":TERMS}
def request_once(open_one,clock,phase,target,meta):
    # Future authorized caller only. Exactly one standard request; no retry or redirect.
    timing(phase,target,clock())
    with open_one(urllib.request.Request(URL,method="GET"),timeout=30) as r:
        meta.update({"http_status":r.status,"content_type":r.headers.get_content_type(),"content_length_header":r.headers.get("Content-Length"),"last_modified":r.headers.get("Last-Modified"),"etag":r.headers.get("ETag")})
        need(r.status==200 and r.geturl()==URL,"HTTP_IDENTITY")
        raw=r.read(CAP+1);received=clock();meta["received_utc"]=iso(received)
    need(len(raw)<=CAP,"SIZE_CAP")
    if meta["content_length_header"] is not None:need(int(meta["content_length_header"])==len(raw),"CONTENT_LENGTH")
    need(raw.startswith(b"PK\x03\x04"),"NOT_ZIP")
    return raw,received

def write_exclusive(p,b):
    with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
def js(p,o):write_exclusive(p,(json.dumps(o,sort_keys=True,indent=2)+"\n").encode())
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--expected-user",required=True)
    parser.add_argument("--phase",choices=("TARGET","FINAL_CATCHUP"),required=True)
    parser.add_argument("--target-month",type=int)
    parser.add_argument("--protocol",type=pathlib.Path,required=True)
    parser.add_argument("--terms-recheck",type=pathlib.Path,required=True)
    parser.add_argument("--terms-recheck-sha256",required=True)
    parser.add_argument("--private-dir",type=pathlib.Path,required=True)
    parser.add_argument("--execute-approved-local",action="store_true")
    args=parser.parse_args();os.umask(0o077)
    need(args.execute_approved_local and getpass.getuser()==args.expected_user and os.getuid()!=0,"USER_OR_APPROVAL")
    need(args.protocol.is_file() and not args.protocol.is_symlink() and args.terms_recheck.is_file() and not args.terms_recheck.is_symlink(),"INPUT_FILE")
    t=now();prot=args.protocol.read_bytes();terms_raw=args.terms_recheck.read_bytes()
    p=preflight(args.phase,args.target_month,prot,terms_raw,args.terms_recheck_sha256,t)
    a=args.private_dir
    need(a.parent.is_dir() and not a.parent.is_symlink() and a.parent.stat().st_mode&0o777==0o700,"PRIVATE_PARENT")
    a.mkdir(mode=0o700,exist_ok=False)
    marker={"status":"ONE_REQUEST_ATTEMPT_LOCK","request_count_max":1,"url":URL,"start_utc":iso(t),"protocol_commit":COMMIT,"protocol_blob":PROTOCOL_BLOB,"protocol_sha256":PROTOCOL_SHA,"source_code_sha256":sha(pathlib.Path(__file__).read_bytes()),**p}
    js(a/"attempt.json",marker)
    write_exclusive(a/"terms-recheck.json",terms_raw)
    receipt={**marker,"attempted":0,"status":"HOLD","market_rows_output":0,"score_calls":0,"target_locks":0}
    try:
        # Verify final pre-request boundary and unchanged terms pin before one request.
        start=now();preflight(args.phase,args.target_month,prot,terms_raw,args.terms_recheck_sha256,start)
        receipt["request_started_utc"]=iso(start)
        def actual_open(req,timeout):
            receipt["attempted"]+=1
            need(receipt["attempted"]==1,"ONE_REQUEST_ONLY")
            return urllib.request.build_opener(NoRedirect).open(req,timeout=timeout)
        raw,received=request_once(actual_open,now,args.phase,args.target_month,receipt)
        write_exclusive(a/"source.zip",raw)
        need((a/"source.zip").read_bytes()==raw and (a/"source.zip").stat().st_mode&0o777==0o600,"PRIVATE_SOURCE_PIN")
        receipt.update({"raw_sha256":sha(raw),"bytes":len(raw),"raw_mode":"0600"})
        # If a target deadline passes during receipt, retain original bytes and HOLD.
        validate_terms(terms_raw,args.terms_recheck_sha256,received)
        receipt.update(source_metadata(raw,args.phase,args.target_month,received))
        receipt["status"]="PASS_LOCAL_SOURCE_METADATA_ONLY"
    except urllib.error.HTTPError as e:receipt.update({"http_status":e.code,"error":"HTTP_REFUSED"})
    except ValueError as e:receipt["error"]=str(e) if re.fullmatch(r"[A-Z_]+",str(e)) else "CONTRACT_VALUE"
    except Exception as e:receipt["error"]="NETWORK_OR_STRUCTURE_"+type(e).__name__
    receipt["end_utc"]=iso(now());js(a/"receipt.json",receipt);print(json.dumps(receipt,sort_keys=True))
    return 0 if receipt["status"]=="PASS_LOCAL_SOURCE_METADATA_ONLY" else 2
if __name__=="__main__":raise SystemExit(main())
