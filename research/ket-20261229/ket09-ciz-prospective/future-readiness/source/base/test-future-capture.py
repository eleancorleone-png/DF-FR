"""Offline synthetic tests. No actual HTTP, disk write, or market values."""
import argparse,datetime as dt,hashlib,io,json,pathlib,urllib.error,zipfile
from email.message import Message

def run_checks(G,prot):
    UTC=dt.timezone.utc
    t=dt.datetime(2027,1,28,12,tzinfo=UTC)
    late=dt.datetime(2027,2,1,tzinfo=UTC)
    final=dt.datetime(2028,2,25,tzinfo=UTC)
    checks=[]
    def ck(name,ok):
        if not ok:raise AssertionError(name)
        checks.append(name)
    def reject(name,fn,reason):
        try:fn()
        except ValueError as e:ck(name,str(e)==reason)
        else:raise AssertionError(name+"_ACCEPTED")
    def b(o):return json.dumps(o,sort_keys=True).encode()
    def sha(x):return hashlib.sha256(x).hexdigest()
    def terms(t):
        return {"schema":"DF_FR_KET09_ACTUAL_TERMS_RECHECK_V1","library_url":G["LIBRARY"],"source_url":G["URL"],"html_sha256":"a"*64,"http_status":200,"checked_utc":t.isoformat().replace("+00:00","Z"),"academic_private_use":True,"no_redistribution":True,"source_link_verified":True}
    term=b(terms(t))
    def panel(start,end,columns=None,section=None,duplicate=False,skip=None,name="10_Industry_Portfolios.csv"):
        d=start;rows=[]
        while d<=end:
            if d!=skip:rows.append(str(d)+","+(",".join(["SYNTHETIC_NOT_PARSED"]*10)))
            if duplicate and d==start:rows.append(rows[-1])
            d=G["shift"](d,1)
        payload=(section or G["SECTION"])+"\n,"+",".join(columns or G["COLS"])+"\n"+"\n".join(rows)+"\n"
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED) as z:z.writestr(name,payload)
        return buf.getvalue()
    pre=G["preflight"]("TARGET",202702,prot,term,sha(term),t)
    ck("PROTOCOL_AND_TERMS_PIN",pre["required_cutoff_month"]==202611 and pre["prior_terms_html_sha256"]=="a"*64)
    reject("WRONG_PROTOCOL",lambda:G["preflight"]("TARGET",202702,prot+b" ",term,sha(term),t),"PROTOCOL_PIN")
    reject("BAD_TERMS_PIN",lambda:G["preflight"]("TARGET",202702,prot,term,"0"*64,t),"TERMS_PIN")
    term_bad=terms(t);term_bad["academic_private_use"]=False;q=b(term_bad)
    reject("TERMS_REFUSAL",lambda:G["preflight"]("TARGET",202702,prot,q,sha(q),t),"TERMS_HOLD")
    term_bad=terms(t); term_bad["checked_utc"]="2027-01-27T12:00:00Z";q=b(term_bad)
    reject("STALE_TERMS_RECHECK",lambda:G["preflight"]("TARGET",202702,prot,q,sha(q),t),"TERMS_CLOCK")
    term_bad=terms(t);term_bad["checked_utc"]="2027-01-28T12:01:00Z";q=b(term_bad)
    reject("FUTURE_TERMS_RECHECK",lambda:G["preflight"]("TARGET",202702,prot,q,sha(q),t),"TERMS_CLOCK")
    reject("EXPIRED_TARGET_CLOCK",lambda:G["timing"]("TARGET",202702,late),"TARGET_CLOCK")
    reject("EARLY_TARGET_CLOCK",lambda:G["timing"]("TARGET",202702,dt.datetime(2026,12,29,tzinfo=UTC)),"TARGET_CLOCK")
    reject("JAN_OLD_TARGET_EXCLUDED",lambda:G["timing"]("TARGET",202701,t),"TARGET_SCOPE")
    reject("FINAL_BEFORE_COHORT_END",lambda:G["timing"]("FINAL_CATCHUP",None,t),"FINAL_CATCHUP_CLOCK")
    raw=panel(202512,202611)
    m=G["source_metadata"](raw,"TARGET",202702,t)
    ck("VALID_FEATURE_WINDOW",m["latest_month"]==202611 and m["date_count"]==12 and m["required_cutoff_month"]==202611 and m["columns"]==G["COLS"])
    reject("INSUFFICIENT_FEATURE_CUTOFF",lambda:G["source_metadata"](panel(202411,202610),"TARGET",202702,t),"TARGET_FEATURE_LABELS")
    reject("INCOMPLETE_CURRENT_MONTH",lambda:G["source_metadata"](panel(202512,202701),"TARGET",202702,t),"FUTURE_OR_INCOMPLETE_MONTH")
    reject("FUTURE_TARGET_LABEL",lambda:G["source_metadata"](panel(202512,202702),"TARGET",202702,t),"FUTURE_OR_INCOMPLETE_MONTH")
    reject("WRONG_ORDINAL",lambda:G["source_metadata"](panel(202512,202611,columns=list(reversed(G["COLS"]))),"TARGET",202702,t),"MONTHLY_HEADER")
    reject("WRONG_SECTION",lambda:G["source_metadata"](panel(202512,202611,section="Equal Weighted Monthly"),"TARGET",202702,t),"MONTHLY_SECTION")
    reject("DUPLICATE_DATE",lambda:G["source_metadata"](panel(202512,202611,duplicate=True),"TARGET",202702,t),"DATE_COUNT")
    reject("MISSING_MONTH",lambda:G["source_metadata"](panel(202411,202611,skip=202605),"TARGET",202702,t),"DATE_CONTIGUITY")
    reject("WRONG_MEMBER",lambda:G["source_metadata"](panel(202512,202611,name="wrong.csv"),"TARGET",202702,t),"ZIP_MEMBER")
    reject("NOT_ZIP",lambda:G["source_metadata"](b"bad","TARGET",202702,t),"ZIP_CONTRACT")
    f=G["source_metadata"](panel(202701,202712),"FINAL_CATCHUP",None,final)
    ck("FINAL_COVERAGE",f["latest_month"]==202712 and f["required_cutoff_month"]==202712 and not f["fixed_feature_window_available_labels"])
    reject("FINAL_MISSING_DECEMBER",lambda:G["source_metadata"](panel(202612,202711),"FINAL_CATCHUP",None,final),"FINAL_OUTCOME_LABELS")
    calls=[]
    class Response:
        status=200
        def __init__(self):
            self.headers=Message();self.headers["Content-Type"]="application/zip";self.headers["Content-Length"]=str(len(raw))
        def __enter__(self):return self
        def __exit__(self,*a):pass
        def geturl(self):return G["URL"]
        def read(self,n):return raw[:n]
    def opener(req,timeout):
        calls.append((req.full_url,req.get_method(),timeout));return Response()
    meta={};rr,stamp=G["request_once"](opener,lambda:t,"TARGET",202702,meta)
    ck("ONE_SIMULATED_HTTP",rr==raw and stamp==t and len(calls)==1 and calls[0]==(G["URL"],"GET",30) and meta["http_status"]==200 and meta["received_utc"].endswith("Z"))
    n=len(calls)
    reject("LATE_NO_REQUEST",lambda:G["request_once"](opener,lambda:late,"TARGET",202702,{}),"TARGET_CLOCK")
    ck("LATE_CALL_COUNT_UNCHANGED",len(calls)==n)
    def refusal(req,timeout):
        calls.append((req.full_url,req.get_method(),timeout));raise urllib.error.HTTPError(req.full_url,403,"test",None,None)
    try:G["request_once"](refusal,lambda:t,"TARGET",202702,{})
    except urllib.error.HTTPError as e:ck("DENIAL_NO_RETRY",e.code==403 and len(calls)==n+1)
    else:raise AssertionError("DENIAL_ACCEPTED")
    # Late response may be retained privately by main, never get a PASS receipt.
    clocks=iter((t,late));got,stamp=G["request_once"](opener,lambda:next(clocks),"TARGET",202702,{})
    reject("DEADLINE_CROSSED_DURING_RECEIPT",lambda:G["source_metadata"](got,"TARGET",202702,stamp),"TARGET_CLOCK")
    ck("FUTURE_INPUT_VALUES_NOT_PARSED",m["unit"].endswith("NOT_VALUE_PARSED"))
    return {"status":"PASS_SCOPED_FUTURE_RECEIPT_METADATA_SYNTHETIC_ONLY","checks":checks,"count":len(checks),"simulated_requests":len(calls),"actual_gets":0,"score_calls":0,"target_locks":0,"filesystem_writes":0,"physical_private_file_lifecycle":"NOT_RETESTED_REUSE_JAN_ACTUAL","original_jan_accessed":False,"terms_evidence":"SYNTHETIC_ONLY_NO_AUTHORIZATION"}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=pathlib.Path,required=True);p.add_argument("--protocol",type=pathlib.Path,required=True);a=p.parse_args()
    G={"__name__":"future_capture_test"};exec(compile(a.source.read_bytes(),str(a.source),"exec"),G)
    print(json.dumps(run_checks(G,a.protocol.read_bytes()),sort_keys=True))
