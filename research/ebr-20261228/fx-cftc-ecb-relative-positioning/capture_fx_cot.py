"""One bounded official CFTC TFF Futures Only historical acquisition. No values printed."""
import csv,datetime as dt,hashlib,io,json,os,stat,sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import build_opener,HTTPRedirectHandler,Request
from urllib.error import HTTPError
HOST="https://publicreporting.cftc.gov/resource/gpe5-46if.csv"
FIELDS=("id","market_and_exchange_names","report_date_as_yyyy_mm_dd","contract_market_name","cftc_contract_market_code","cftc_market_code","open_interest_all","lev_money_positions_long","lev_money_positions_short","lev_money_positions_spread","futonly_or_combined")
WHERE="cftc_contract_market_code in ('096742','097741') AND report_date_as_yyyy_mm_dd >= '2016-12-01T00:00:00' AND report_date_as_yyyy_mm_dd < '2023-01-01T00:00:00'"
LIMIT=1000; MAX_BYTES=524288
URL=HOST+"?"+urlencode({"$select":",".join(FIELDS),"$where":WHERE,"$order":"report_date_as_yyyy_mm_dd,cftc_contract_market_code,id","$limit":LIMIT})
def require(x,code):
    if not x: raise ValueError(code)
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def writeonce(path,b):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    require(path.read_bytes()==b,"WRITE_READBACK")
def private_empty(p):
    require(p.is_dir() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o700 and not any(p.iterdir()),"PRIVATE_EMPTY_REQUIRED")
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def header_only(b):
    r=csv.reader(io.StringIO(b.decode("utf-8-sig"),newline=""))
    require(tuple(next(r,[]))==FIELDS,"EXACT_HEADER")
    n=0
    for row in r:
        require(len(row)==len(FIELDS),"ROW_SHAPE");n+=1
    require(0<n<LIMIT,"ROW_COUNT_OR_PAGINATION")
    return n
def control():
    good=(",".join(FIELDS)+"\n"+",".join(["x"]*len(FIELDS))+"\n").encode()
    assert header_only(good)==1
    bad=[b"x\n1\n",(",".join(FIELDS)+"\n").encode(),good+b"x\n",(",".join(FIELDS)+"\n"+(",".join(["x"]*len(FIELDS))+"\n")*LIMIT).encode()]
    for b in bad:
        try:header_only(b)
        except ValueError:pass
        else:raise AssertionError("EXPECTED_REFUSAL")
    assert URL.startswith(HOST+"?") and "2023-01-01" in URL and "096742" in URL and "097741" in URL
    return {"status":"PASS_SYNTHETIC_CAPTURE_CONTROLS","checks":6,"network_requests":0}
def acquire(p):
    private_empty(p)
    writeonce(p/"request.private.json",encode({"status":"ATTEMPT_RESERVED_NO_RETRY","url":URL,"max_bytes":MAX_BYTES}))
    try:
        opener=build_opener(NoRedirect())
        with opener.open(Request(URL,headers={"Accept":"text/csv","User-Agent":"DF-FR public historical research"}),timeout=60) as r:
            require(r.status==200 and r.geturl()==URL,"HTTP_OR_REDIRECT")
            require(r.headers.get_content_type() in ("text/csv","application/csv","application/octet-stream"),"CONTENT_TYPE")
            b=r.read(MAX_BYTES+1)
            require(0<len(b)<=MAX_BYTES,"RESPONSE_SIZE")
            received=dt.datetime.now(dt.timezone.utc).isoformat()
            metadata={"http_status":r.status,"content_type":r.headers.get_content_type(),"received_utc":received}
        writeonce(p/"cot.private.csv",b)
        count=header_only(b)
        result={"status":"PASS_SCOPED_FIXED_CFTC_SOURCE","bytes":len(b),"sha256":sha(b),"rows":count,"http_attempts_reserved":1,"retry":0,**metadata}
    except Exception as exc:
        result={"status":"HOLD_CAPTURE_NO_RETRY","error_type":type(exc).__name__,"http_status":exc.code if isinstance(exc,HTTPError) else None,"http_attempts_reserved":1,"retry":0}
    writeonce(p/"capture-receipt.json",encode(result))
    print(json.dumps(result,sort_keys=True,allow_nan=False))
    return 0 if result["status"].startswith("PASS") else 2
if __name__=="__main__":
    if sys.argv[1:]==["--controls"]: print(json.dumps(control(),sort_keys=True))
    elif len(sys.argv)==3 and sys.argv[1]=="--execute-approved-once":sys.exit(acquire(Path(sys.argv[2])))
    else:sys.exit("USAGE")
