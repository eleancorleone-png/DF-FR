#!/usr/bin/env python3
"""EBR-R T-bill cash-flow baseline; read-only historical government data, no execution."""
import argparse, datetime as dt, decimal, hashlib, json, os, pathlib, re, stat, sys, urllib.parse, urllib.request
from fractions import Fraction as F
D=decimal.Decimal
CENT=D("0.01")
FACE=D(10000)
CAP=500_000
TERMS={"13-Week":8,"26-Week":4}
FIELDS=("record_date","cusip","security_type","security_term","auction_date","issue_date","maturity_date","price_per100")
URL="https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query?"+urllib.parse.urlencode([
 ("fields",",".join(FIELDS)),
 ("filter","issue_date:gte:2017-01-01,issue_date:lte:2019-12-31,security_type:eq:Bill,security_term:in:(13-Week,26-Week)"),
 ("sort","issue_date,security_term,auction_date,cusip"),("format","json"),("page[number]","1"),("page[size]","1000")])
START=dt.date(2017,1,1)
END=dt.date(2019,12,31)
class Hold(Exception):pass
def need(x,r):
    if not x:raise Hold(r)
def day(s):
    need(isinstance(s,str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}",s) is not None,"DATE_FORMAT")
    try:return dt.date.fromisoformat(s)
    except ValueError:raise Hold("DATE_INVALID")
def sha(b):return hashlib.sha256(b).hexdigest()
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def write(p,o):
    with open(p,"xb") as f:
        f.write((json.dumps(o,sort_keys=True,indent=2)+"\n").encode());f.flush();os.fsync(f.fileno())
def cost(price):
    # Official nearest penny, half-up for strictly positive bill prices.
    return (FACE*price/100).quantize(CENT,rounding=decimal.ROUND_HALF_UP)
def literal_cost(price):
    x=F(str(price))*10000
    # cents = face 10000 USD * price per 100 USD * 100 cents/USD
    return D((2*x.numerator+x.denominator)//(2*x.denominator))/100
def validate(data):
    need(isinstance(data,dict) and isinstance(data.get("data"),list) and isinstance(data.get("meta"),dict) and isinstance(data.get("links"),dict),"RESPONSE_SHAPE")
    rows=data["data"];m=data["meta"]
    need(0<len(rows)<=1000 and m.get("count")==m.get("total-count")==len(rows) and m.get("total-pages")==1 and data["links"].get("next") is None,"PAGINATION_OR_EMPTY")
    out={}
    for r in rows:
        need(isinstance(r,dict) and set(r)==set(FIELDS),"FIELDS")
        need(r["security_type"]=="Bill" and r["security_term"] in TERMS,"SECURITY_IDENTITY")
        need(isinstance(r["cusip"],str) and re.fullmatch(r"[0-9A-Z]{9}",r["cusip"]) is not None,"CUSIP")
        record,auction,issue,maturity=[day(r[k]) for k in ("record_date","auction_date","issue_date","maturity_date")]
        need(START<=issue<=END and auction<issue<maturity and record<=issue,"DATE_CONTRACT")
        s=r["price_per100"]
        need(isinstance(s,str) and re.fullmatch(r"\d{1,3}(?:\.\d{1,6})?",s) is not None,"PRICE_FORMAT")
        price=D(s);need(0<price<=100,"PRICE_RANGE")
        k=(r["security_term"],issue)
        need(k not in out,"DUPLICATE_TERM_ISSUE")
        out[k]=(maturity,price,auction,r["cusip"])
    return out
def compute(rows):
    common=sorted(i for (term,i) in rows if term=="13-Week" and i.year==2017 and ("26-Week",i) in rows)
    need(bool(common),"NO_COMMON_2017")
    start=common[0];results={}
    for term,n in TERMS.items():
        cash=FACE; nxt=start; payments=[]; status="MAX_SCHEDULE_COMPLETED"; legs=0; discount=0; principal_redeemed=0
        for k in range(n):
            row=rows.get((term,nxt))
            if row is None:
                # Do not use a later issue or any different term.
                status="CANCELED_NO_EXACT_MATCH";break
            end,price,auction,_=row
            need(nxt<end<=END and auction<nxt,"INCOMPLETE_OR_DATE")
            c=cost(price);need(c==literal_cost(price),"INDEPENDENT_CENT_ORACLE")
            need(cash>=c,"INSUFFICIENT_CASH")
            cash-=c
            payments.append((nxt,-c))
            discount+=FACE-c;legs+=1
            # Whole contract to maturity; redeem face before same-day possible successor debit.
            cash+=FACE;principal_redeemed+=FACE
            payments.append((end,FACE))
            nxt=end
        need(legs>=1 and cash==FACE+discount and cash==FACE+sum((x[1] for x in payments),D(0)),"CASH_ORACLE")
        results[term]={"status":status,"legs":legs,"scheduled_max_legs":n,"elapsed_days":(nxt-start).days,"terminal_cash_usd":str(cash.quantize(CENT)),"gross_cash_gain_usd":str(discount.quantize(CENT)),"principal_redeemed_usd":str(principal_redeemed.quantize(CENT)),"nominal_return_pct":str((discount/FACE*100).quantize(D("0.0001"))),"net_cash_oracle":True,"all_positions_matured":True}
    same=results["13-Week"]["elapsed_days"]==results["26-Week"]["elapsed_days"]
    return {"status":"PASS_SCOPED_HISTORICAL_CASH_CONTRACT","population_rows":len(rows),"common_2017_issue_dates":len(common),
        "initial_virtual_cash_usd":"10000.00","fixed_face_usd":"10000.00","results":results,
        "common_fully_matured_horizon":same,"comparison":"COMPARABLE_SAME_ELAPSED" if same else "DISTINCT_ELAPSED_NO_RANK",
        "pricing_scope":"historical auction price; hypothetical allocation only","fees_taxes_actual_allocation":"UNKNOWN","formal_qualification":"NONE"}
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
def acquire(p):
    need(not urllib.request.getproxies(),"PROXY_ACTIVE")
    write(p/"attempt.json",{"url":URL,"attempt":1,"start":now()})
    with urllib.request.build_opener(NoRedirect()).open(urllib.request.Request(URL,headers={"User-Agent":"DF-FR academic historical cash-flow research"}),timeout=60) as r:
        need(r.status==200 and r.geturl()==URL,"HTTP_OR_REDIRECT")
        length=r.headers.get("Content-Length")
        need(length is None or 0<int(length)<=CAP,"HTTP_LENGTH")
        b=r.read(CAP+1)
        need(0<len(b)<=CAP and (length is None or int(length)==len(b)),"BODY_LENGTH")
        receipt={"status":r.status,"bytes":len(b),"sha256":sha(b),"received_at":now(),"etag":r.headers.get("ETag"),"last_modified":r.headers.get("Last-Modified")}
    with open(p/"auctions.raw","xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    write(p/"receipt.json",receipt)
    result=compute(validate(json.loads(b)))
    result["receipt"]=receipt
    write(p/"aggregate.json",result)
    print(json.dumps(result,sort_keys=True));return 0
def control():
    c=0
    assert cost(D("99.123456"))==literal_cost(D("99.123456"))==D("9912.35");c+=1
    assert cost(D("99.000050"))==literal_cost(D("99.000050"))==D("9900.01");c+=1
    assert cost(D("100"))==FACE;c+=1
    def fixture():
        rs=[]
        for t,n in TERMS.items():
            start=dt.date(2017,1,5)
            for k in range(n):
                end=start+dt.timedelta(days=91 if t=="13-Week" else 182)
                auction=start-dt.timedelta(days=3)
                rs.append(dict(zip(FIELDS,(str(auction),"912345678","Bill",t,str(auction),str(start),str(end),"99.00"))))
                start=end
        return {"data":rs,"meta":{"count":len(rs),"total-count":len(rs),"total-pages":1},"links":{"next":None}}
    f=fixture();v=validate(f);r=compute(v)
    assert r["results"]["13-Week"]["terminal_cash_usd"]=="10800.00" and r["results"]["26-Week"]["terminal_cash_usd"]=="10400.00" and r["common_fully_matured_horizon"];c+=1
    del v[("13-Week",dt.date(2017,4,6))]
    r=compute(v);assert r["results"]["13-Week"]["legs"]==1 and r["results"]["13-Week"]["terminal_cash_usd"]=="10100.00" and not r["common_fully_matured_horizon"];c+=1
    for mutate,reason in ((lambda f:f["meta"].update({"total-pages":2}),"PAGINATION_OR_EMPTY"),(lambda f:f["data"][0].update({"issue_date":"2020-01-01"}),"DATE_CONTRACT"),(lambda f:f["data"][0].update({"price_per100":"null"}),"PRICE_FORMAT"),(lambda f:f["data"][1].update(f["data"][0]),"DUPLICATE_TERM_ISSUE"),(lambda f:f["data"][0].update({"security_term":"17-Week"}),"SECURITY_IDENTITY")):
        f=fixture();mutate(f)
        try:validate(f);raise AssertionError("not rejected")
        except Hold as e:assert str(e)==reason;c+=1
    print(json.dumps({"status":"PASS_SYNTHETIC","controls":c,"network_get":0,"url":URL}));return 0
def main():
    a=argparse.ArgumentParser();g=a.add_mutually_exclusive_group(required=True)
    g.add_argument("--control",action="store_true");g.add_argument("--execute-approved-local",action="store_true")
    a.add_argument("--private-dir",type=pathlib.Path);args=a.parse_args()
    os.umask(0o077)
    if args.control:return control()
    p=args.private_dir
    if p is None or not p.is_dir() or p.is_symlink() or any(p.iterdir()) or stat.S_IMODE(p.stat().st_mode)!=0o700 or os.geteuid()==0:
        print(json.dumps({"status":"HOLD_PRIVATE_DIR"}));return 2
    try:return acquire(p)
    except Hold as e:reason=str(e)
    except Exception as e:reason=type(e).__name__
    write(p/"hold.json",{"status":"HOLD","reason":reason,"time":now()})
    print(json.dumps({"status":"HOLD","reason":reason}));return 2
if __name__=="__main__":sys.exit(main())
