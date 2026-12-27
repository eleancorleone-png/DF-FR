"""Fixed public-reference descriptive study. No market execution or generic fetch."""
import argparse,datetime as dt,hashlib,json,os,re,ssl,sys
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import urllib.request as U
import urllib.error as E
import xml.etree.ElementTree as X
ROOT=Path(__file__).resolve().parent
PROTOCOL="5dc3d9d9942c0b9219aaf288f7b96b8f3c54c547dc9e5f84a385653a1136b21f"
YEARS=(2022,2023,2024)
URLS={y:f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value={y}" for y in YEARS}
MAX=2*1024*1024
A="{http://www.w3.org/2005/Atom}"
D="{http://schemas.microsoft.com/ado/2007/08/dataservices}"
M="{http://schemas.microsoft.com/ado/2007/08/dataservices/metadata}"
FIELDS=("BC_2YEAR","BC_5YEAR","BC_10YEAR")
BREAK=dt.date(2022,10,19)
class Hold(ValueError):pass
def need(v,reason):
    if not v:raise Hold(reason)
def sha(b):return hashlib.sha256(b).hexdigest()
def stamp():return dt.datetime.now(dt.timezone.utc).isoformat()
def raw_read(p):
    need(p.is_file() and not p.is_symlink(),"INPUT_NOT_REGULAR")
    with p.open("rb") as f:b=f.read(MAX+1)
    need(len(b)<=MAX,"INPUT_TOO_LARGE");return b
def save(p,r):
    b=(json.dumps(r,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    return sha(b)
def protocol():
    b=raw_read(ROOT/"preregistered-protocol.json");need(sha(b)==PROTOCOL,"PROTOCOL_PIN")
    p=json.loads(b);need(p["source"]["urls"]==list(URLS.values()),"URL_PIN")
    return p
def one(parent,tag):
    a=parent.findall(tag);need(len(a)==1,"XML_REQUIRED_SINGLE_FIELD");return a[0]
def parse(raw,year,annual=True):
    need(len(raw)<=MAX and b"<!DOCTYPE" not in raw.upper() and b"<!ENTITY" not in raw.upper(),"XML_DTD_OR_SIZE")
    root=X.fromstring(raw);need(root.tag==A+"feed","XML_FEED")
    need(not any(x.get("rel","").lower()=="next" for x in root.findall(A+"link")),"PAGINATION_NOT_ALLOWED")
    entries=root.findall(A+"entry");rows={};seen=set();missing=Counter()
    for e in entries:
        p=one(one(e,A+"content"),M+"properties")
        date=one(p,D+"NEW_DATE");v=(date.text or "").strip()
        need(re.fullmatch(r"\d{4}-\d{2}-\d{2}T00:00:00(?:\.0+)?",v) is not None,"DATE_LABEL")
        day=dt.date.fromisoformat(v[:10]);need(day.year==year and day.weekday()<5,"DATE_SCOPE")
        need(day not in seen,"DUPLICATE_DATE");seen.add(day);vals=[]
        for name in FIELDS:
            n=p.findall(D+name);need(len(n)<=1,"DUPLICATE_FIELD")
            if not n:missing[name]+=1;vals.append(None);continue
            z=n[0];value=(z.text or "").strip();null=z.get(M+"null","false")
            need(null in ("true","false"),"NULL_FIELD")
            if null=="true":need(not value,"NULL_WITH_VALUE")
            if null=="true" or not value:missing[name]+=1;vals.append(None);continue
            need(re.fullmatch(r"[+]?\d{1,3}(?:\.\d{1,8})?",value) is not None,"RATE_FORMAT")
            vals.append(Q(value)*100)
        if None not in vals:rows[day]=tuple(vals)
    if annual:
        need(200<=len(entries)<=366 and len(rows)>=200,"ANNUAL_COVERAGE_HOLD")
        need(min(seen).month==1 and max(seen).month==12 and min(rows).month==1 and max(rows).month==12,"YEAR_ENDPOINT_COVERAGE")
    info={"year":year,"source_entries":len(entries),"complete_dates":len(rows),"excluded_dates":len(seen)-len(rows),"missing_fields":{k:missing[k] for k in FIELDS}}
    return rows,info
class NoRedirect(U.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def download(private,receipt):
    protocol();need(not private.exists() and not receipt.exists(),"OUTPUT_EXISTS")
    private.mkdir(mode=0o700)
    records=[];out={"protocol_sha256":PROTOCOL,"source_sha256":sha(raw_read(Path(__file__))),"requests":records,"actual_get_attempts":0,"status":"HOLD_ACQUISITION","market_execution":False,"no_frozen_oos_read":True}
    opener=U.build_opener(NoRedirect(),U.HTTPSHandler(context=ssl.create_default_context()))
    for y,url in URLS.items():
        r={"year":y,"url":url,"start_utc":stamp()};records.append(r);out["actual_get_attempts"]+=1
        try:
            req=U.Request(url,headers={"Accept":"application/atom+xml, application/xml, text/xml","Accept-Encoding":"identity","User-Agent":"DF-FR-research-reference/1.0"},method="GET")
            with opener.open(req,timeout=30) as resp:
                r["http_status"]=resp.status
                need(resp.status==200 and resp.geturl()==url,"HTTP_STATUS_OR_DESTINATION")
                typ=resp.headers.get_content_type();r["content_type"]=typ
                need(typ in ("application/atom+xml","application/xml","text/xml"),"CONTENT_TYPE")
                need(resp.headers.get("Content-Encoding","identity").lower()=="identity","CONTENT_ENCODING")
                body=resp.read(MAX+1);need(len(body)<=MAX,"RESPONSE_TOO_LARGE")
                declared=resp.headers.get("Content-Length")
                if declared is not None:need(declared.isdigit() and int(declared)==len(body),"CONTENT_LENGTH")
                r.update(bytes=len(body),sha256=sha(body),http_date=resp.headers.get("Date"),last_modified=resp.headers.get("Last-Modified"),etag=resp.headers.get("ETag"))
            with (private/f"{y}.xml").open("xb") as f:f.write(body);f.flush();os.fsync(f.fileno())
            _,info=parse(body,y);r.update(status="PRESERVED_AND_SCHEMA_CHECKED",schema=info,end_utc=stamp())
        except Exception as ex:
            r.update(status="HOLD",reason=str(ex) if isinstance(ex,Hold) else type(ex).__name__,end_utc=stamp())
            if isinstance(ex,E.HTTPError):r["http_status"]=ex.code
            save(receipt,out);return out
    out["status"]="COMPLETE_FIXED_PRIVATE_CAPTURE";save(receipt,out);return out
def pairs(rows):
    days=sorted(rows);out=[]
    for l,r in zip(days,days[1:]):
        d2,d5,d10=(b-a for a,b in zip(rows[l],rows[r]))
        e0=d5-d10;e1=d5-(5*d2+3*d10)/8
        out.append((l,r,d2-d10,e0,e1))
    return out
def stats(rows):
    count=len(rows);diff=[abs(x[3])-abs(x[4]) for x in rows]
    ea=sum((abs(x[3]) for x in rows),Q(0));eb=sum((abs(x[4]) for x in rows),Q(0))
    return {"n":count,"sum_abs_parallel_bp":str(ea),"sum_abs_slope_bp":str(eb),"sum_improvement_bp":str(ea-eb),
      "mae_parallel_bp":str(ea/count) if count else None,"mae_slope_bp":str(eb/count) if count else None,"mean_improvement_bp":str((ea-eb)/count) if count else None,
      "sum_signed_parallel_bp":str(sum((x[3] for x in rows),Q(0))),"sum_signed_slope_bp":str(sum((x[4] for x in rows),Q(0))),
      "sum_squared_parallel_bp2":str(sum((x[3]**2 for x in rows),Q(0))),"sum_squared_slope_bp2":str(sum((x[4]**2 for x in rows),Q(0))),
      "slope_wins":sum(x>0 for x in diff),"ties":sum(x==0 for x in diff),"slope_losses":sum(x<0 for x in diff)}
def diagnostics(rows):
    a=[x for x in rows if abs(x[2])>=10];b=[x for x in rows if abs(x[2])<10]
    one=[x for x in rows if (x[1]-x[0]).days==1];many=[x for x in rows if (x[1]-x[0]).days>=2]
    return {"all":stats(rows),"twist":stats(a),"non_twist":stats(b),"twist_fraction":str(Q(len(a),len(rows))) if rows else None,"twist_direction_2y_minus_10y_positive":sum(x[2]>0 for x in a),"twist_direction_negative":sum(x[2]<0 for x in a),
       "calendar_gap_histogram":dict(sorted(Counter((x[1]-x[0]).days for x in rows).items())),"gap_1":stats(one),"gap_2plus":stats(many)}
def analyze(private,receipt,pin,out):
    protocol();need(not out.exists(),"OUTPUT_EXISTS")
    b=raw_read(receipt);need(sha(b)==pin,"ACQUISITION_RECEIPT_PIN");r=json.loads(b)
    need(r["status"]=="COMPLETE_FIXED_PRIVATE_CAPTURE" and r["protocol_sha256"]==PROTOCOL and r["source_sha256"]==sha(raw_read(Path(__file__))) and r["actual_get_attempts"]==3,"CAPTURE_IDENTITY")
    need([v["year"] for v in r["requests"]]==list(YEARS),"CAPTURE_YEARS")
    years={};groups={}
    for y,rec in zip(YEARS,r["requests"]):
        body=raw_read(private/f"{y}.xml");need(rec["url"]==URLS[y] and rec["status"]=="PRESERVED_AND_SCHEMA_CHECKED" and len(body)==rec["bytes"] and sha(body)==rec["sha256"],"RAW_PIN")
        data,info=parse(body,y);need(info==rec["schema"],"SCHEMA_RECEIPT_PIN");years[y]=pairs(data);groups[str(y)]={"coverage":info,**diagnostics(years[y])}
    pre=[x for x in years[2022] if x[1]<BREAK];post=[x for x in years[2022] if x[0]>=BREAK];cross=[x for x in years[2022] if x[0]<BREAK<=x[1]]
    need(len(pre)+len(post)+len(cross)==len(years[2022]),"BREAK_PARTITION")
    test=years[2023]+years[2024];primary=diagnostics(test);mean=Q(primary["all"]["mean_improvement_bp"])
    result={"status":"COMPLETE_SCOPED_CMT_DESCRIPTION","primary":"SUPPORTED_SCOPED_DESCRIPTION" if mean>=1 else "NOT_SUPPORTED_AT_MATERIAL_THRESHOLD","material_threshold_bp":"1",
      "protocol_sha256":PROTOCOL,"source_sha256":sha(raw_read(Path(__file__))),"acquisition_receipt_sha256":pin,"groups":groups,
      "2022_before_input_change":diagnostics(pre),"2022_after_input_change":diagnostics(post),"2022_cross_input_change":diagnostics(cross),
      "2023_2024_pooled":primary,"source_attribution":"U.S. Department of the Treasury, Office of Debt Management; public CC0 1.0; derived aggregates only.",
      "historical_first_availability":"UNKNOWN","historical_revision_vintage":"UNKNOWN","scope":"same-observation reference curve reconstruction, not prediction or executable price, no formal qualification","real_orders":0,"no_frozen_oos_read":True}
    save(out,result);return result
def toy():
    def row(date,vs):
        return '<entry><content><m:properties><d:NEW_DATE>'+date+'T00:00:00</d:NEW_DATE>'+''.join(f'<d:{k}>{v}</d:{k}>' for k,v in zip(FIELDS,vs))+'</m:properties></content></entry>'
    head='<feed xmlns="http://www.w3.org/2005/Atom" xmlns:d="http://schemas.microsoft.com/ado/2007/08/dataservices" xmlns:m="http://schemas.microsoft.com/ado/2007/08/dataservices/metadata">'
    x=row("2022-01-03",("1","1","1"));y=row("2022-01-04",("1.08","1.05","1"));z=row("2022-01-06",("1.2","1.125","1"));missing=row("2022-01-05",("1.1","","1"))
    r,info=parse((head+x+y+missing+z+"</feed>").encode(),2022,False);q=diagnostics(pairs(r))
    need(info["complete_dates"]==3 and info["excluded_dates"]==1 and q["all"]["sum_abs_parallel_bp"]=="25/2" and q["all"]["sum_abs_slope_bp"]=="0" and q["twist"]["n"]==1 and q["calendar_gap_histogram"]=={1:1,2:1},"TOY_ARITHMETIC")
    for bad in (head+x+x+"</feed>",head+x+'<link rel="next" href="x"/></feed>'):
        try:parse(bad.encode(),2022,False)
        except Hold:pass
        else:raise Hold("TOY_NEGATIVE_ACCEPTED")
    return {"status":"PASS_FIXED_LITERAL_CMT_CONTROLS","missing_no_fill":True,"exact_bp_weights":True,"gap_retained":True,"twist_inclusive":True,"duplicate_and_pagination_refused":True,"actual_get_attempts":0,"real_orders":0}
def main():
    os.umask(0o077);p=argparse.ArgumentParser();p.add_argument("action",choices=("control","acquire","analyze"));p.add_argument("--private",type=Path);p.add_argument("--receipt",type=Path);p.add_argument("--receipt-sha");p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    try:
        protocol()
        if a.action=="control":r=toy();save(a.output,r)
        elif a.action=="acquire":need(a.private is not None,"PRIVATE_REQUIRED");r=download(a.private,a.output)
        else:need(a.private is not None and a.receipt is not None and a.receipt_sha is not None,"ANALYZE_INPUTS");r=analyze(a.private,a.receipt,a.receipt_sha,a.output)
        print(json.dumps({"status":r["status"],"output_sha256":sha(raw_read(a.output))},sort_keys=True));return 2 if r["status"].startswith("HOLD") else 0
    except Exception as ex:
        print(json.dumps({"status":"HOLD","reason":str(ex) if isinstance(ex,Hold) else type(ex).__name__,"real_orders":0},sort_keys=True));return 2
if __name__=="__main__":raise SystemExit(main())
