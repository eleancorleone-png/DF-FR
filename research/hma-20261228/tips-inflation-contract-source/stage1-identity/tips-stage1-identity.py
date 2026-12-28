"""TIPS Stage1 official fixed historical identity metadata only; no economic fields."""
import argparse,collections,datetime as dt,hashlib,json,os,pathlib,re,stat,sys,urllib.error,urllib.parse,urllib.request
FIELDS=["record_date","cusip","security_type","security_term","auction_date","announcemt_date","issue_date","dated_date","maturity_date","reopening","inflation_index_security","original_cusip","original_issue_date","original_dated_date","original_security_term","first_int_payment_date","int_payment_frequency","first_int_period","cpi_base_reference_period","callable","floating_rate","back_dated","back_dated_date"]
LABELS={"record_date":"Record Date","cusip":"CUSIP","security_type":"Security Type","security_term":"Security Term","auction_date":"Auction Date","announcemt_date":"Announcement Date","issue_date":"Issue Date","dated_date":"Dated Date","maturity_date":"Maturity Date","reopening":"Reopening","inflation_index_security":"Inflation Index Security","original_cusip":"Original CUSIP","original_issue_date":"Original Issue Date","original_dated_date":"Original Dated Date","original_security_term":"Original Security Term","first_int_payment_date":"First Interest Payment Date","int_payment_frequency":"Frequency Of Interest Payments","first_int_period":"First Interest Period","cpi_base_reference_period":"CPI Base Reference Period","callable":"Callable","floating_rate":"Floating Rate","back_dated":"Back Dated","back_dated_date":"Back Dated Date"}
TYPES={"record_date":"DATE","cusip":"STRING","security_type":"STRING","security_term":"STRING","auction_date":"DATE","announcemt_date":"DATE","issue_date":"DATE","dated_date":"DATE","maturity_date":"DATE","reopening":"STRING","inflation_index_security":"STRING","original_cusip":"STRING","original_issue_date":"DATE","original_dated_date":"DATE","original_security_term":"STRING","first_int_payment_date":"DATE","int_payment_frequency":"STRING","first_int_period":"STRING","cpi_base_reference_period":"STRING","callable":"STRING","floating_rate":"STRING","back_dated":"STRING","back_dated_date":"DATE"}
BASE="https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query"
FILTER="auction_date:gte:2010-01-01,auction_date:lte:2019-12-31,maturity_date:lte:2024-12-31,security_term:eq:5-Year"
PAGE=1000;CAP=2000000
QUERY=urllib.parse.urlencode({"fields":",".join(FIELDS),"filter":FILTER,"sort":"auction_date,cusip,issue_date","page[size]":str(PAGE),"page[number]":"1"})
URL=BASE+"?"+QUERY
START=dt.date(2010,1,1);LAST=dt.date(2019,12,31);MATMAX=dt.date(2024,12,31)
class Hold(Exception):pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k):return None
def req(ok,code):
    if not ok:raise Hold(code)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+"\n").encode("utf-8")
def private_write(path,b):
    fd=os.open(str(path),os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    req(stat.S_IMODE(path.stat().st_mode)==0o600 and path.read_bytes()==b,"PRIVATE_READBACK")
def rawval(v):
    if v is None or v in ("","null","NULL"):return None
    req(type(v) is str,"SOURCE_VALUE_TYPE")
    return v.strip() or None
def date(v):
    s=rawval(v)
    if s is None:return None
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",s):return None
    try:return dt.date.fromisoformat(s)
    except ValueError:return None
def checkdigit(prefix):
    total=0
    for i,k in enumerate(prefix):
        v=int(k) if k.isdigit() else ord(k)-55
        v*=1 if i%2==0 else 2;total+=v//10+v%10
    return str((-total)%10)
def cusip(v):
    x=rawval(v)
    return x if x is not None and re.fullmatch(r"[A-Z0-9]{8}[0-9]",x) and x[-1]==checkdigit(x[:8]) else None
def validate_response(x):
    req(type(x) is dict and type(x.get("data")) is list and type(x.get("meta")) is dict,"RESPONSE_SHAPE")
    m=x["meta"];rows=x["data"]
    req(m.get("count")==len(rows)==m.get("total-count") and m.get("total-pages")==1 and 1<=len(rows)<=PAGE,"PAGINATION_OR_EMPTY")
    req(m.get("labels")==LABELS and m.get("dataTypes")==TYPES,"HISTORICAL_SCHEMA_MISMATCH")
    req(x.get("links",{}).get("next") is None,"NEXT_PAGE")
    for row in rows:
        req(type(row) is dict and set(row)==set(FIELDS),"ROW_KEYS")
        req(all(v is None or type(v) is str for v in row.values()),"ROW_TYPES")
        ad=date(row["auction_date"]);mat=date(row["maturity_date"])
        req(ad is not None and START<=ad<=LAST and mat is not None and mat<=MATMAX and rawval(row["security_term"])=="5-Year","SERVER_FILTER_MISMATCH")
    return rows
def classify(row):
    # Exactly five-year reported term and explicit first issue are needed.
    # Null original fields are not themselves evidence of reopening or first issue.
    if rawval(row["reopening"])=="Yes":return "REOPENING_EXCLUDED",None
    if rawval(row["reopening"])!="No":return "HOLD_REOPENING_UNKNOWN",None
    typ=rawval(row["security_type"]);ix=rawval(row["inflation_index_security"])
    if typ in ("Note","TIPS") and ix=="Yes":leg="TIPS"
    elif typ=="Note" and ix=="No":leg="NOMINAL"
    else:return "HOLD_TYPE_OR_INFLATION_FLAG",None
    if rawval(row["callable"])=="Yes" or rawval(row["floating_rate"])=="Yes":return "HOLD_NONSTANDARD_CONTRACT",None
    if rawval(row["callable"]) not in (None,"No") or rawval(row["floating_rate"]) not in (None,"No"):return "HOLD_CONTRACT_FLAG_UNKNOWN",None
    x=cusip(row["cusip"]);a=date(row["auction_date"]);ann=date(row["announcemt_date"]);di=date(row["dated_date"]);iss=date(row["issue_date"]);mat=date(row["maturity_date"])
    if x is None or any(z is None for z in (a,ann,di,iss,mat)) or not ann<=a<=iss<mat or not di<=iss or not START<=a<=LAST or mat>MATMAX:return "HOLD_IDENTITY_DATE_CHAIN",None
    # Original Security Term given, if not null, must agree with current exact first-issue term.
    if rawval(row["original_security_term"]) not in (None,"5-Year"):return "HOLD_ORIGINAL_TERM_CONFLICT",None
    for key,expected,parse in (("original_cusip",x,cusip),("original_issue_date",iss,date),("original_dated_date",di,date)):
        if rawval(row[key]) is not None and parse(row[key])!=expected:return "HOLD_ORIGINAL_FIELD_CONFLICT",None
    try:five=di.replace(year=di.year+5)
    except ValueError:return "HOLD_DATED_LEAP_AMBIGUITY",None
    if abs((mat-five).days)>31:return "HOLD_FIVE_YEAR_DATE_CONFLICT",None
    if rawval(row["back_dated"]) not in (None,"No","Yes"):return "HOLD_BACKDATED_FLAG",None
    bd=rawval(row["back_dated_date"])
    if bd is not None and date(bd) is None:return "HOLD_BACKDATED_DATE",None
    # Coupon/calendar metadata not used in pairing; preserved as availability flags, not claimed complete.
    first=date(row["first_int_payment_date"])
    contract_flags={"first_interest_date_valid":first is not None and di<first<=mat,"frequency_present":rawval(row["int_payment_frequency"]) is not None,"first_period_present":rawval(row["first_int_period"]) is not None,"cpi_base_reference_period_present":rawval(row["cpi_base_reference_period"]) is not None,"original_cusip_present":rawval(row["original_cusip"]) is not None,"original_issue_date_present":rawval(row["original_issue_date"]) is not None,"original_dated_date_present":rawval(row["original_dated_date"]) is not None,"original_term_present":rawval(row["original_security_term"]) is not None,"callable_flag_explicit_no":rawval(row["callable"])=="No","floating_flag_explicit_no":rawval(row["floating_rate"])=="No"}
    candidate={"leg":leg,"cusip":x,"auction_date":a.isoformat(),"issue_date":iss.isoformat(),"maturity_date":mat.isoformat(),"dated_date":di.isoformat(),"auction_month":a.isoformat()[:7],"contract_flags":contract_flags}
    return "CANDIDATE_ORIGINAL",candidate
def pair(candidates):
    T=[c for c in candidates if c["leg"]=="TIPS"];N=[c for c in candidates if c["leg"]=="NOMINAL"]
    edges=[]
    for t in T:
        for n in N:
            if t["auction_month"]!=n["auction_month"]:continue
            di=abs((dt.date.fromisoformat(t["issue_date"])-dt.date.fromisoformat(n["issue_date"])).days)
            dm=abs((dt.date.fromisoformat(t["maturity_date"])-dt.date.fromisoformat(n["maturity_date"])).days)
            if di<=31 and dm<=31:edges.append((di,dm,t["cusip"],n["cusip"],t,n))
    used=set();out=[]
    for di,dm,ti,ni,t,n in sorted(edges,key=lambda z:z[:4]):
        if ti in used or ni in used:continue
        used.update((ti,ni));out.append({"TIPS":t,"NOMINAL":n,"issue_gap_days":di,"maturity_gap_days":dm})
    return out,sorted(set(c["cusip"] for c in candidates)-used)
def summarize(rows):
    ledger=[];pre=[];status=collections.Counter()
    for r in rows:
        st,c=classify(r);entry={"status":st,"source_row":r,"candidate":c};ledger.append(entry)
        if c is not None:pre.append(entry)
    # A conflicting repeated original CUSIP is not resolved by choosing a later/earlier row.
    count=collections.Counter(e["candidate"]["cusip"] for e in pre)
    # Also reject duplicate source identity (CUSIP, issue date) wherever explicitly parseable.
    keys=collections.Counter((cusip(r["cusip"]),date(r["issue_date"])) for r in rows if cusip(r["cusip"]) is not None and date(r["issue_date"]) is not None)
    cand=[]
    for e in pre:
        c=e["candidate"];key=(c["cusip"],dt.date.fromisoformat(c["issue_date"]))
        if count[c["cusip"]]!=1 or keys[key]!=1:e["status"]="HOLD_DUPLICATE_ORIGINAL_IDENTITY";e["candidate"]=None
        else:cand.append(c)
    for e in ledger:status[e["status"]]+=1
    pairs,unmatched=pair(cand);by=collections.Counter(c["leg"] for c in cand)
    months={}
    for c in cand:months.setdefault(c["auction_month"],{"TIPS":0,"NOMINAL":0,"pairs":0})[c["leg"]]+=1
    for p in pairs:months[p["TIPS"]["auction_month"]]["pairs"]+=1
    flags={}
    for leg in ("TIPS","NOMINAL"):
        a=[c for c in cand if c["leg"]==leg]
        flags[leg]={k:sum(c["contract_flags"][k] for c in a) for k in (a[0]["contract_flags"] if a else {})}
    result={"status":"PASS_SCOPED_IDENTITY_ONLY" if pairs else "HOLD_NO_MATCHED_IDENTITIES","rows":len(rows),"row_status_counts":dict(status),"original_candidate_counts":dict(by),"matched_pairs":len(pairs),"unmatched_originals":len(unmatched),"monthly_counts":months,"contract_field_presence_counts":flags,"issue_gap_days_range":[min(p["issue_gap_days"] for p in pairs),max(p["issue_gap_days"] for p in pairs)] if pairs else None,"maturity_gap_days_range":[min(p["maturity_gap_days"] for p in pairs),max(p["maturity_gap_days"] for p in pairs)] if pairs else None,"auction_date_range":[min(c["auction_date"] for c in cand),max(c["auction_date"] for c in cand)] if cand else None,"issue_date_range":[min(c["issue_date"] for c in cand),max(c["issue_date"] for c in cand)] if cand else None,"maturity_date_range":[min(c["maturity_date"] for c in cand),max(c["maturity_date"] for c in cand)] if cand else None,"coupon_cashflow_status":"HOLD_NOT_ACQUIRED","initial_settlement_economic_fields":"NOT_REQUESTED","raw_rows_public":0,"real_bids":0,"real_orders":0,"esa":False}
    req(sum(status.values())==len(rows) and 2*len(pairs)+len(unmatched)==len(cand),"PARTITION")
    return result,{"rows":ledger,"matched_pairs":pairs,"unmatched_original_cusips":unmatched}
def controls():
    def mk(prefix,leg="TIPS",auction="2010-04-23",issue="2010-04-30",dated="2010-04-15",mat="2015-04-15"):
        return dict.fromkeys(FIELDS,None)|{"cusip":prefix+checkdigit(prefix),"security_type":"Note","security_term":"5-Year","auction_date":auction,"announcemt_date":"2010-04-15","issue_date":issue,"dated_date":dated,"maturity_date":mat,"reopening":"No","inflation_index_security":"Yes" if leg=="TIPS" else "No"}
    t=mk("123456AB");n=mk("123456AC","NOMINAL",dated="2010-04-30",mat="2015-04-30")
    req(classify(t)[0]=="CANDIDATE_ORIGINAL","NULL_ORIG_FIRST_ALLOWED")
    req(classify(t|{"reopening":"Yes"})[0]=="REOPENING_EXCLUDED","REOPENING")
    req(classify(t|{"reopening":None})[0]=="HOLD_REOPENING_UNKNOWN","AMBIGUOUS")
    req(classify(t|{"original_issue_date":"2009-01-01"})[0]=="HOLD_ORIGINAL_FIELD_CONFLICT","CONFLICT")
    req(classify(t|{"original_security_term":"10-Year"})[0]=="HOLD_ORIGINAL_TERM_CONFLICT","TERM_CONFLICT")
    req(classify(t|{"inflation_index_security":None})[0]=="HOLD_TYPE_OR_INFLATION_FLAG","UNKNOWN_TYPE")
    req(classify(t|{"cusip":"000000000","dated_date":"2011-01-01"})[0]=="HOLD_IDENTITY_DATE_CHAIN","BAD_DATE")
    a,b=summarize([t,n]);req(a["matched_pairs"]==1 and a["maturity_gap_days_range"]==[15,15],"PAIR")
    a,_=summarize([t,t,n]);req(a["matched_pairs"]==0 and a["row_status_counts"]["HOLD_DUPLICATE_ORIGINAL_IDENTITY"]==2,"DUPLICATE")
    another=mk("123456AD","NOMINAL",issue="2010-06-01",dated="2010-05-31",mat="2015-05-31")
    a,_=summarize([t,another]);req(a["matched_pairs"]==0,"GAP_BOUND")
    a,_=summarize([n,t]);req(a["matched_pairs"]==1,"ORDER_INVARIANCE")
    req(set(FIELDS).isdisjoint({"price_per100","high_yield","int_rate","index_ratio_on_issue_date","ref_cpi_on_dated_date","ref_cpi_on_issue_date","adj_price","unadj_price"}),"NO_ECONOMIC_FIELDS")
    print(json.dumps({"status":"PASS","controls":12,"real_gets":0,"raw_rows_public":0}))
def execute(out):
    p=pathlib.Path(out)
    req(p.is_dir() and stat.S_IMODE(p.stat().st_mode)&0o077==0,"PRIVATE_DIR")
    req(not any((p/k).exists() for k in ("attempt.json","source.raw.json","identity-ledger.json","aggregate.json")),"NO_REPEAT_OR_OVERWRITE")
    # A durable exclusive attempt marker precedes the one permissible request.
    private_write(p/"attempt.json",canon({"url":URL,"attempt":1,"scope":"IDENTITY_METADATA_ONLY"}))
    r={"status":"HOLD","url":URL,"attempts":1,"raw_rows_public":0,"real_orders":0}
    try:
        op=urllib.request.build_opener(NoRedirect())
        with op.open(urllib.request.Request(URL,headers={"Accept":"application/json"}),timeout=45) as response:
            r["http_status"]=response.status
            req(response.status==200 and response.geturl()==URL,"HTTP_IDENTITY")
            req(response.headers.get_content_type()=="application/json","CONTENT_TYPE")
            raw=response.read(CAP+1)
        req(len(raw)<=CAP,"SOURCE_SIZE_CAP");private_write(p/"source.raw.json",raw)
        r.update(source_bytes=len(raw),source_sha256=sha(raw))
        rows=validate_response(json.loads(raw));result,ledger=summarize(rows)
        ledgerbytes=canon(ledger);private_write(p/"identity-ledger.json",ledgerbytes)
        r.update(result);r.update(identity_ledger_bytes=len(ledgerbytes),identity_ledger_sha256=sha(ledgerbytes),source_schema_verified=True)
    except urllib.error.HTTPError as e:r.update(reason="HTTPError",http_status=e.code)
    except Hold as e:r["reason"]=str(e)
    except Exception as e:r["reason"]=type(e).__name__
    private_write(p/"aggregate.json",canon(r));print(json.dumps(r,sort_keys=True,indent=2))
    return 0 if r["status"]=="PASS_SCOPED_IDENTITY_ONLY" else 2
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--control",action="store_true");p.add_argument("--execute",action="store_true");p.add_argument("--private-dir");a=p.parse_args()
    try:
        req(a.control!=a.execute,"EXACT_ONE_MODE")
        if a.control:req(a.private_dir is None,"CONTROL_SCOPE");controls()
        else:req(a.private_dir is not None,"PRIVATE_DIR_REQUIRED");sys.exit(execute(a.private_dir))
    except Hold as e:print(json.dumps({"status":"HOLD","reason":str(e)}));sys.exit(2)
    except Exception as e:print(json.dumps({"status":"HOLD","reason":type(e).__name__}));sys.exit(2)
