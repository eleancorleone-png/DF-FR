import hashlib,datetime as dt,json,os,pathlib,getpass,urllib.request,urllib.error,zipfile,io,re,sys
from urllib.parse import urlsplit
ROOT=pathlib.Path(__file__).resolve().parent
URL="https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/10_Industry_Portfolios_CSV.zip"
COMMIT="c067a94e545998b633b2105041066ae6e92a3633"
PROTOCOL_BLOB="ef09b2d83846d3964e2240467370bcb94ab1e585"
HTML_SHA="94625eb857a0615be01c91a9e96e09be748130b0845e3d28a2640335299947c0"
CAP=10*1024*1024
INNER_CAP=32*1024*1024
COLS=["NoDur","Durbl","Manuf","Enrgy","HiTec","Telcm","Shops","Hlth","Utils","Other"]
def now():return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00","Z")
def sha(b):return hashlib.sha256(b).hexdigest()
def js(p,o):
    with p.open("xb") as f:
        f.write((json.dumps(o,sort_keys=True,indent=2)+"\n").encode()); f.flush(); os.fsync(f.fileno())
def need(ok,reason):
    if not ok:raise ValueError(reason)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def main():
    os.umask(0o077)
    need(len(sys.argv)==3 and sys.argv[1]=="--expected-user" and getpass.getuser()==sys.argv[2] and os.getuid()!=0,"USER")
    need(ROOT.stat().st_mode&0o777==0o700,"DIRECTORY_MODE")
    prot=(ROOT/"protocol-pre-acquisition.json").read_bytes()
    need(hashlib.sha1(b"blob "+str(len(prot)).encode()+b"\x00"+prot).hexdigest()==PROTOCOL_BLOB,"PROTOCOL_BLOB_PIN")
    q=json.loads(prot)
    need(q["source"]["exact_csv_zip"]==URL and q["source"]["official_html_qualification"]["sha256"]==HTML_SHA and q["source"]["terms"].startswith("Author permits academic-style") and q["cohort"]["target_months"].startswith("202701"),"PROTOCOL_INPUT")
    a=ROOT/"actual"
    a.mkdir(mode=0o700,exist_ok=False)
    marker={"status":"ONE_REQUEST_ATTEMPT_LOCK","request_count_max":1,"url":URL,"start_utc":now(),"protocol_commit":COMMIT,"protocol_blob":PROTOCOL_BLOB,"protocol_sha256":sha(prot),"source_code_sha256":sha(pathlib.Path(__file__).read_bytes()),"prior_terms_html_sha256":HTML_SHA,"terms":"Academic-style private local research; no raw redistribution; recheck before future acquisitions; attribution Eugene F. Fama and Kenneth R. French, Kenneth French Data Library, underlying CRSP"}
    js(a/"attempt.json",marker)
    receipt={**marker,"attempted":1,"status":"HOLD","market_rows_output":0,"score_calls":0,"target_locks":0}
    try:
        with urllib.request.build_opener(NoRedirect).open(urllib.request.Request(URL,method="GET"),timeout=30) as r:
            receipt.update({"http_status":r.status,"content_type":r.headers.get_content_type(),"content_length_header":r.headers.get("Content-Length"),"last_modified":r.headers.get("Last-Modified"),"etag":r.headers.get("ETag")})
            need(r.status==200 and r.geturl()==URL,"HTTP_IDENTITY")
            raw=r.read(CAP+1)
            receipt["received_utc"]=now()
        need(len(raw)<=CAP,"SIZE_CAP")
        if receipt["content_length_header"] is not None:need(int(receipt["content_length_header"])==len(raw),"CONTENT_LENGTH")
        need(raw.startswith(b"PK\x03\x04"),"NOT_ZIP")
        with (a/"source.zip").open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
        need((a/"source.zip").read_bytes()==raw and (a/"source.zip").stat().st_mode&0o777==0o600,"PRIVATE_SOURCE_PIN")
        receipt.update({"raw_sha256":sha(raw),"bytes":len(raw),"raw_mode":"0600"})
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            members=z.infolist()
            need(len(members)==1 and not members[0].is_dir() and members[0].file_size<=INNER_CAP,"ZIP_CONTRACT")
            item=members[0];name=item.filename
            need("/" not in name and "\\" not in name and name.lower().endswith(".csv"),"ZIP_MEMBER")
            text=z.read(item).decode("ascii")
            receipt.update({"member_name":name,"member_bytes":item.file_size,"member_crc32":format(item.CRC,"08x")})
        section="Average Value Weighted Returns -- Monthly"
        lines=text.splitlines()
        marker_indices=[i for i,l in enumerate(lines) if l.strip()==section]
        need(len(marker_indices)==1,"MONTHLY_SECTION")
        i=marker_indices[0]+1
        while i<len(lines) and not lines[i].strip():i+=1
        headers=[x.strip() for x in lines[i].split(",")]
        need(headers==[""]+COLS,"MONTHLY_HEADER")
        dates=[];i+=1
        while i<len(lines):
            line=lines[i]
            token=line.split(",",1)[0].strip()
            if not re.fullmatch(r"\d{6}",token):break
            d=int(token);need(1<=d%100<=12,"DATE")
            need(line.count(",")==10,"COLUMN_COUNT")
            dates.append(d);i+=1
        need(len(dates)>=12 and len(set(dates))==len(dates),"DATE_COUNT")
        def prev(d):return d-1 if d%100>1 else (d//100-1)*100+12
        need(all(prev(b)==a for a,b in zip(dates,dates[1:])),"DATE_CONTIGUITY")
        need(dates[0]<=202511 and 202610 in dates,"JAN_FEATURE_LABELS")
        need(dates[-1]<202701,"FUTURE_TARGET_IN_SOURCE")
        # Only record header and date metadata. Values never parsed or output.
        receipt.update({"section":section,"columns":COLS,"date_count":len(dates),"first_month":dates[0],"latest_month":dates[-1],"jan_fixed_feature_window_available_labels":True,"unit":"PERCENT_MONTHLY_SIMPLE_TOTAL_RETURN_AUTHOR_CONTRACT_NOT_VALUE_PARSED","ciz_identity":"OFFICIAL_CURRENT_AUTHOR_URL_AND_2025_RELEASE_DECLARATION","status":"PASS_LOCAL_SOURCE_METADATA_ONLY"})
    except urllib.error.HTTPError as e:receipt.update({"http_status":e.code,"error":"HTTP_REFUSED"})
    except ValueError as e:receipt["error"]=str(e) if re.fullmatch(r"[A-Z_]+",str(e)) else "CONTRACT_VALUE"
    except Exception as e:receipt["error"]="NETWORK_OR_STRUCTURE_"+type(e).__name__
    receipt["end_utc"]=now();js(a/"receipt.json",receipt);print(json.dumps(receipt,sort_keys=True))
    return 0 if receipt["status"]=="PASS_LOCAL_SOURCE_METADATA_ONLY" else 2
if __name__=="__main__":raise SystemExit(main())
