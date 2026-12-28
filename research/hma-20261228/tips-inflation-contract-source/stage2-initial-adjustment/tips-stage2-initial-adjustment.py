"""Scoped original TIPS initial-settlement arithmetic; exact private Stage1 identities only."""
import argparse,collections,decimal as de,hashlib,json,os,pathlib,re,stat,sys,urllib.error,urllib.parse,urllib.request
IDS=["cusip","security_type","security_term","auction_date","issue_date","dated_date","maturity_date","reopening","inflation_index_security","original_cusip","original_issue_date","original_dated_date","original_security_term"]
FIELDS=["cusip","security_type","security_term","auction_date","issue_date","dated_date","maturity_date","reopening","inflation_index_security","original_cusip","original_issue_date","original_dated_date","original_security_term","unadj_price","adj_price","unadj_accrued_int_per1000","adj_accrued_int_per1000","index_ratio_on_issue_date","ref_cpi_on_dated_date","ref_cpi_on_issue_date","price_per100"]
LABELS={"cusip":"CUSIP","security_type":"Security Type","security_term":"Security Term","auction_date":"Auction Date","issue_date":"Issue Date","dated_date":"Dated Date","maturity_date":"Maturity Date","reopening":"Reopening","inflation_index_security":"Inflation Index Security","original_cusip":"Original CUSIP","original_issue_date":"Original Issue Date","original_dated_date":"Original Dated Date","original_security_term":"Original Security Term","unadj_price":"Unadjusted Price","adj_price":"Adjusted Price","unadj_accrued_int_per1000":"Unadjusted Accrued Interest per $1,000","adj_accrued_int_per1000":"Adjusted Accrued Interest per $1,000","index_ratio_on_issue_date":"Index Ratio On Issue Date","ref_cpi_on_dated_date":"Reference CPI On Dated Date","ref_cpi_on_issue_date":"Reference CPI On Issue Date","price_per100":"Price per $100"}
TYPES={"cusip":"STRING","security_type":"STRING","security_term":"STRING","auction_date":"DATE","issue_date":"DATE","dated_date":"DATE","maturity_date":"DATE","reopening":"STRING","inflation_index_security":"STRING","original_cusip":"STRING","original_issue_date":"DATE","original_dated_date":"DATE","original_security_term":"STRING","unadj_price":"NUMBER","adj_price":"NUMBER","unadj_accrued_int_per1000":"NUMBER","adj_accrued_int_per1000":"NUMBER","index_ratio_on_issue_date":"NUMBER","ref_cpi_on_dated_date":"NUMBER","ref_cpi_on_issue_date":"NUMBER","price_per100":"STRING"}
BASE="https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query"
FILTER="auction_date:gte:2010-01-01,auction_date:lte:2019-12-31,maturity_date:lte:2024-12-31,security_term:eq:5-Year,reopening:eq:No"
S1_SHA="bf697d1164759cd429e403ab29b55604406dd2cfae88f6c5584c7d8b0ec03914"
LEDGER_SHA="ca7a35a62537f712ed6b22d937bdb51c1f36e1f3557a455d8991629f6472c4a5"
D=de.Decimal;de.getcontext().prec=40
Q5=D(".00001");Q6=D(".000001");CAP=500000;PAGE=100
class Hold(Exception):pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k):return None
def req(ok,k):
    if not ok:raise Hold(k)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+"\n").encode("utf-8")
def private_write(path,b):
    fd=os.open(str(path),os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    req(stat.S_IMODE(path.stat().st_mode)==0o600 and path.read_bytes()==b,"PRIVATE_READBACK")
def val(x):
    return None if x is None or x in ("","null","NULL") else x.strip() if type(x) is str else x
def number(x):
    z=val(x)
    if type(z) is not str or not re.fullmatch(r"[+-]?\d+(?:\.\d+)?",z):return None
    try:
        x=D(z)
        return x if x.is_finite() and abs(x)<=D("1000000") else None
    except de.DecimalException:return None
def quant(x,q):return x.quantize(q,rounding=de.ROUND_HALF_UP)
def ratio5(issue,dated):
    req(issue>0 and dated>0,"CPI_POSITIVE")
    return quant((issue/dated).quantize(Q6,rounding=de.ROUND_DOWN),Q5)
def rounded_compatible(unadj,ratio,observed,q):
    predicted=quant(unadj*ratio,q)
    exact=predicted==observed
    # Input display rounding half-unit and output display rounding half-unit, no ratio tolerance.
    lo=(unadj-q/2)*ratio;hi=(unadj+q/2)*ratio
    compatible=lo<=observed+q/2 and hi>=observed-q/2
    st="EXACT" if exact else "ROUNDING_INTERVAL_COMPATIBLE_ONLY" if compatible else "FAIL"
    return st,str(abs(predicted-observed)),str(predicted)
def exact_display(x,q):return x is not None and x==quant(x,q)
def examine(row):
    r={}
    c0=number(row["ref_cpi_on_dated_date"]);c1=number(row["ref_cpi_on_issue_date"]);ir=number(row["index_ratio_on_issue_date"])
    if any(x is None for x in (c0,c1,ir)):
        r["ratio"]={"status":"HOLD_MISSING_OR_INVALID"}
    elif any(x<=0 or not exact_display(x,Q5) for x in (c0,c1,ir)):
        r["ratio"]={"status":"HOLD_UNIT_OR_PRECISION"}
    elif row["issue_date"]==row["dated_date"] and c0!=c1:
        r["ratio"]={"status":"FAIL_SAME_DATE_CPI"}
    else:
        predicted=ratio5(c1,c0)
        r["ratio"]={"status":"EXACT" if predicted==ir else "FAIL","error":str(abs(predicted-ir)),"computed":str(predicted)}
    for tag,a,b,q,allow_zero in (("price","unadj_price","adj_price",Q6,False),("accrued","unadj_accrued_int_per1000","adj_accrued_int_per1000",Q5,True)):
        x=number(row[a]);y=number(row[b])
        if x is None or y is None:r[tag]={"status":"HOLD_MISSING_OR_INVALID"};continue
        if not exact_display(x,q) or not exact_display(y,q) or (min(x,y)<0 if allow_zero else min(x,y)<=0):
            r[tag]={"status":"HOLD_UNIT_OR_PRECISION"};continue
        if r["ratio"]["status"]!="EXACT":
            r[tag]={"status":"HOLD_RATIO_UNVERIFIED"};continue
        st,error,pred=rounded_compatible(x,ir,y,q)
        r[tag]={"status":st,"error":error,"computed":pred}
    alias=number(row["price_per100"]);unadj=number(row["unadj_price"]);adj=number(row["adj_price"])
    if alias is None or unadj is None or adj is None:r["price_per100_relation"]="HOLD_MISSING"
    elif alias==unadj and alias==adj:r["price_per100_relation"]="EQUALS_BOTH"
    elif alias==unadj:r["price_per100_relation"]="EQUALS_UNADJUSTED_ONLY"
    elif alias==adj:r["price_per100_relation"]="EQUALS_ADJUSTED_ONLY"
    else:r["price_per100_relation"]="EQUALS_NEITHER"
    okay={"EXACT","ROUNDING_INTERVAL_COMPATIBLE_ONLY"}
    if r["ratio"]["status"]=="EXACT" and r["price"]["status"] in okay and r["accrued"]["status"] in okay:
        # Private illustrative combined initial invoice per100 based on separately reported units,
        # not an independent published settlement total or actual award/payoff.
        r["reported_component_sum_per100"]=str(number(row["adj_price"])+number(row["adj_accrued_int_per1000"])/10)
    else:r["reported_component_sum_per100"]=None
    return r
def cohort(stage1,ledgerpath):
    raw=pathlib.Path(stage1).read_bytes();lb=pathlib.Path(ledgerpath).read_bytes()
    req(len(raw)==84273 and sha(raw)==S1_SHA and len(lb)==234193 and sha(lb)==LEDGER_SHA,"STAGE1_PINS")
    x=json.loads(raw);ledger=json.loads(lb)
    req(type(x.get("data")) is list and len(x["data"])==131 and type(ledger.get("rows")) is list and len(ledger["rows"])==131 and type(ledger.get("matched_pairs")) is list and len(ledger["matched_pairs"])==11,"STAGE1_COUNTS")
    req([e["source_row"] for e in ledger["rows"]]==x["data"],"STAGE1_LEDGER_BINDING")
    strict=[e for e in ledger["rows"] if e["status"]=="CANDIDATE_ORIGINAL" and e["candidate"]["leg"]=="TIPS"]
    req(len(strict)==11 and len({e["candidate"]["cusip"] for e in strict})==11,"STAGE1_TIPS_COUNT")
    selected={}
    for p in ledger["matched_pairs"]:
        req(p["TIPS"]["leg"]=="TIPS" and p["NOMINAL"]["leg"]=="NOMINAL" and p["TIPS"]["auction_month"]==p["NOMINAL"]["auction_month"] and 0<=p["issue_gap_days"]<=31 and 0<=p["maturity_gap_days"]<=31,"STAGE1_PAIR")
        t=p["TIPS"];i=t["cusip"];choices=[e for e in strict if e["candidate"]==t]
        req(len(choices)==1 and i not in selected and re.fullmatch(r"[A-Z0-9]{8}[0-9]",i),"STAGE1_IDENTITY")
        r=choices[0]["source_row"]
        req(r["cusip"]==i and r["reopening"]=="No" and r["inflation_index_security"]=="Yes" and r["security_term"]=="5-Year","STAGE1_ORIGINAL");selected[i]={k:r[k] for k in IDS}
    req(len(selected)==11 and set(selected)=={e["candidate"]["cusip"] for e in strict},"STAGE1_COMPLETE")
    return selected
def url(selected):
    # This URL contains private source identifiers: never include in public output.
    ids=sorted(selected);req(len(ids)==11 and all(re.fullmatch(r"[A-Z0-9]{8}[0-9]",x) for x in ids),"QUERY_ID_COUNT")
    query=urllib.parse.urlencode({"fields":",".join(FIELDS),"filter":FILTER+",cusip:in:("+",".join(ids)+")","sort":"auction_date,cusip,issue_date","page[size]":str(PAGE),"page[number]":"1"})
    return BASE+"?"+query
def validate_response(x,selected):
    req(type(x) is dict and type(x.get("data")) is list and type(x.get("meta")) is dict,"RESPONSE_SHAPE")
    m=x["meta"];rows=x["data"]
    req(m.get("count")==len(rows)==m.get("total-count")==11 and m.get("total-pages")==1 and x.get("links",{}).get("next") is None,"RESPONSE_COUNT_OR_PAGE")
    req(m.get("labels")==LABELS and m.get("dataTypes")==TYPES,"RESPONSE_SCHEMA")
    seen=set()
    for r in rows:
        req(type(r) is dict and set(r)==set(FIELDS) and all(v is None or type(v) is str for v in r.values()),"ROW_SCHEMA")
        i=r["cusip"];req(i in selected and i not in seen,"IDENTITY_SET")
        req(all(val(r[k])==val(selected[i][k]) for k in IDS),"IDENTITY_FIELDS")
        seen.add(i)
    req(seen==set(selected),"IDENTITY_ALL")
    return rows
def aggregate(rows):
    items=[];counts={k:collections.Counter() for k in ("ratio","price","accrued","alias")};errors={k:[] for k in ("ratio","price","accrued")};complete=0;dated_equal=0
    for r in rows:
        a=examine(r);items.append({"source_row":r,"check":a});dated_equal+=r["dated_date"]==r["issue_date"]
        for k in ("ratio","price","accrued"):
            counts[k][a[k]["status"]]+=1
            if "error" in a[k]:errors[k].append(D(a[k]["error"]))
        counts["alias"][a["price_per100_relation"]]+=1
        complete+=a["reported_component_sum_per100"] is not None
    req(all(sum(v.values())==11 for v in counts.values()),"AGGREGATE_PARTITION")
    exact=counts["ratio"]["EXACT"]==11 and counts["price"]["EXACT"]==11 and counts["accrued"]["EXACT"]==11
    out={"status":"PASS_SCOPED_EXACT_FIELDS" if exact else "PASS_SCOPED_ROUNDING_COMPATIBLE" if complete==11 else "HOLD_PARTIAL_CONTRACT_ARITHMETIC","identity_rows":11,"issue_equals_dated_count":dated_equal,"test_counts":{k:dict(v) for k,v in counts.items()},"max_absolute_displayed_arithmetic_errors":{k:str(max(v)) if v else None for k,v in errors.items()},"complete_component_sum_count":complete,"price_per100_semantic_status":"CONDITIONAL_EQUALITY_ONLY","complete_holding_status":"HOLD_CPI_ARCHIVE","raw_rows_public":0,"real_orders":0,"real_bids":0,"esa":False}
    return out,items
def controls():
    req(ratio5(D("154.65000"),D("154.63333"))==D("1.00011"),"CFR_RATIO_VECTOR")
    req(ratio5(D("163.29032"),D("161.55484"))==D("1.01074"),"CFR_REOPEN_RATIO_VECTOR")
    req(rounded_compatible(D("99.797017"),D("1.01074"),D("100.868837"),Q6)[0]=="EXACT","CFR_PRICE")
    req(rounded_compatible(D("9.06250"),D("1.01074"),D("9.15983"),Q5)[0]=="EXACT","CFR_ACCRUED_PER1000")
    req(rounded_compatible(D("100.000000"),D("1.10000"),D("110.000001"),Q6)[0]=="ROUNDING_INTERVAL_COMPATIBLE_ONLY","ROUND_INTERVAL")
    req(rounded_compatible(D("100.000000"),D("1.10000"),D("110.000002"),Q6)[0]=="FAIL","ROUND_OUTSIDE")
    z=dict.fromkeys(FIELDS,None)|{"dated_date":"2010-04-15","issue_date":"2010-04-30","ref_cpi_on_dated_date":"161.55484","ref_cpi_on_issue_date":"163.29032","index_ratio_on_issue_date":"1.01074","unadj_price":"99.797017","adj_price":"100.868837","unadj_accrued_int_per1000":"9.06250","adj_accrued_int_per1000":"9.15983","price_per100":"100.868837"}
    a=examine(z);req(a["ratio"]["status"]=="EXACT" and a["price_per100_relation"]=="EQUALS_ADJUSTED_ONLY" and a["reported_component_sum_per100"]=="101.784820","COMPONENTS")
    req(examine(z|{"ref_cpi_on_dated_date":None})["price"]["status"]=="HOLD_RATIO_UNVERIFIED","DEPENDENCY")
    req(examine(z|{"issue_date":"2010-04-15"})["ratio"]["status"]=="FAIL_SAME_DATE_CPI","SAME_DATE_CONFLICT")
    req(examine(z|{"adj_price":None})["reported_component_sum_per100"] is None,"MISSING_NO_FALLBACK")
    req(examine(z|{"unadj_accrued_int_per1000":"0","adj_accrued_int_per1000":"0"})["accrued"]["status"]=="EXACT","ZERO_ACCRUED")
    req(set(FIELDS).isdisjoint({"int_rate","high_yield","low_yield","currently_outstanding","offering_amt"}),"NO_OTHER_ECONOMIC_FIELDS")
    print(json.dumps({"status":"PASS","controls":12,"real_gets":0,"raw_rows_public":0}))
def execute(stage1,ledger,out):
    p=pathlib.Path(out);req(p.is_dir() and stat.S_IMODE(p.stat().st_mode)&0o077==0,"PRIVATE_DIR")
    req(not any((p/k).exists() for k in ("attempt-private.json","source.raw.json","arithmetic-ledger-private.json","aggregate.json")),"NO_REPEAT_OR_OVERWRITE")
    selected=cohort(stage1,ledger);request_url=url(selected);query_digest=sha(request_url.encode("utf-8"))
    private_write(p/"attempt-private.json",canon({"url":request_url,"query_sha256":query_digest,"attempt":1,"scope":"EXACT_PRIVATE_ST1_11_ORIGINALS"}))
    r={"status":"HOLD","endpoint":BASE,"query_sha256":query_digest,"attempts":1,"requested_identities":11,"stage1_source_sha256":S1_SHA,"stage1_ledger_sha256":LEDGER_SHA,"raw_rows_public":0,"real_orders":0}
    try:
        op=urllib.request.build_opener(NoRedirect());request=urllib.request.Request(request_url,headers={"Accept":"application/json"})
        with op.open(request,timeout=45) as response:
            r["http_status"]=response.status;req(response.status==200 and response.geturl()==request_url,"HTTP_IDENTITY")
            req(response.headers.get_content_type()=="application/json","CONTENT_TYPE");raw=response.read(CAP+1)
        req(len(raw)<=CAP,"SOURCE_CAP");private_write(p/"source.raw.json",raw)
        r.update(source_bytes=len(raw),source_sha256=sha(raw))
        rows=validate_response(json.loads(raw),selected);result,items=aggregate(rows)
        lb=canon(items);private_write(p/"arithmetic-ledger-private.json",lb)
        r.update(result);r.update(arithmetic_ledger_bytes=len(lb),arithmetic_ledger_sha256=sha(lb),identity_set_verified=True)
    except urllib.error.HTTPError as e:r.update(reason="HTTPError",http_status=e.code)
    except Hold as e:r["reason"]=str(e)
    except Exception as e:r["reason"]=type(e).__name__
    private_write(p/"aggregate.json",canon(r));print(json.dumps(r,sort_keys=True,indent=2))
    return 0 if r["status"].startswith("PASS_SCOPED") else 2
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--control",action="store_true");p.add_argument("--execute",action="store_true");p.add_argument("--stage1-source");p.add_argument("--stage1-ledger");p.add_argument("--private-dir");a=p.parse_args()
    try:
        req(a.control!=a.execute,"EXACT_ONE_MODE")
        if a.control:req(not any((a.stage1_source,a.stage1_ledger,a.private_dir)),"CONTROL_SCOPE");controls()
        else:req(all((a.stage1_source,a.stage1_ledger,a.private_dir)),"PRIVATE_INPUTS_REQUIRED");sys.exit(execute(a.stage1_source,a.stage1_ledger,a.private_dir))
    except Hold as e:print(json.dumps({"status":"HOLD","reason":str(e)}));sys.exit(2)
    except Exception as e:print(json.dumps({"status":"HOLD","reason":type(e).__name__}));sys.exit(2)
