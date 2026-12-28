"""US Treasury bill contractual cash-flow historical description; no bidding or trading."""
import datetime as dt,decimal as dec,hashlib,json,math,statistics,sys,time,resource,urllib.request,urllib.error,urllib.parse
D=dec.Decimal
dec.getcontext().prec=36
BASE="https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query"
FIELDS=("record_date","cusip","security_type","security_term","auction_date","announcemt_date","issue_date","maturity_date","price_per100","high_discnt_rate","high_investment_rate","auction_format","reopening")
QUERY={"fields":",".join(FIELDS),"filter":"security_type:eq:Bill,auction_date:gte:2021-01-01,auction_date:lte:2024-12-31","sort":"auction_date,cusip,issue_date","page[size]":"10000","page[number]":"1"}
URL=BASE+"?"+urllib.parse.urlencode(QUERY)
TERMS=("13-Week","26-Week")
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):return None
def need(x,s):
 if not x:raise ValueError(s)
def day(s):return dt.date.fromisoformat(s)
def num(s):
 need(s not in (None,"","null"),"MISSING_NUMERIC")
 x=D(s);need(x.is_finite(),"NONFINITE");return x
def ybasis(issue):
 try:return D((issue.replace(year=issue.year+1)-issue).days)
 except ValueError:
  need(issue.month==2 and issue.day==29,"YEAR_BASIS")
  return None # rule refers to same date a year ahead, undefined Feb29; retain cashflow, no claimed rate check
def terms(p,disc,issue,mat):
 r=D((mat-issue).days);need(r>0 and p>0,"CASHFLOW_DOMAIN")
 calc=(D(100)*(1-disc/D(100)*r/D(360))).quantize(D(".000001"),rounding=dec.ROUND_HALF_UP)
 cash=D(100)-p;hold=cash/p
 y=ybasis(issue)
 if y is None:return calc,cash,hold,None,None
 simple=hold*y/r*100
 if r<=y/2: inv=simple
 else:
  a=r/(2*y)-D(".25");b=r/y;c=(p-100)/p
  inv=(-2*c/(b+(b*b-4*a*c).sqrt()))*100 # numerically stable positive/negative root closest zero
 return calc,cash,hold,simple,inv
def summarize(v):
 need(bool(v),"EMPTY_TARGET_GROUP")
 def s(k):
  a=[float(r[k]) for r in v if r[k] is not None]
  return {"n":len(a),"mean":statistics.fmean(a) if a else None,"min":min(a) if a else None,"max":max(a) if a else None}
 return {"n":len(v),"days":s("days"),"discount_cash_per100":s("cash"),"hold_return_fraction":s("hold"),"simple_annual_percent":s("simple"),"quoted_discount_percent":s("disc"),"quoted_investment_percent":s("quoted_inv"),"computed_investment_percent":s("inv"),"price_abs_error_usd_per100":s("perr"),"investment_abs_error_percentage_points":s("ierr"),"price_checks":sum(r["p_ok"] for r in v),"investment_pass":sum(r["i_ok"] is True for r in v),"investment_unchecked_feb29_issue":sum(r["i_ok"] is None for r in v),"over_half_year_quadratic":sum(r["over_half"] for r in v),"record_date_before_auction_count":sum(r["record_before"] for r in v),"reopening_count":sum(r["reopening"]=="Yes" for r in v)}
def calc(rows):
 accepted=[];counts={};seen=set()
 for row in rows:
  need(set(row)==set(FIELDS),"ROW_SCHEMA")
  a=day(row["auction_date"]);need(dt.date(2021,1,1)<=a<=dt.date(2024,12,31),"WINDOW")
  need(row["security_type"]=="Bill","TYPE")
  k=row["security_term"];counts[k]=counts.get(k,0)+1
  if k not in TERMS:continue
  issue=day(row["issue_date"]);mat=day(row["maturity_date"]);ann=day(row["announcemt_date"]);record=day(row["record_date"])
  need(ann<=a<=issue<mat<=dt.date(2025,12,31),"DATE_CHAIN")
  need(row["auction_format"].lower().replace(" ","-")=="single-price","AUCTION_FORMAT")
  need(row["reopening"] in ("Yes","No"),"REOPENING_FIELD")
  need(len(row["cusip"])==9,"CUSIP")
  key=(row["cusip"],issue);need(key not in seen,"DUPLICATE_ISSUE");seen.add(key)
  n=(mat-issue).days;need((84<=n<=98) if k=="13-Week" else (175<=n<=189),"TERM_MISMATCH")
  p=num(row["price_per100"]);d=num(row["high_discnt_rate"]);q=num(row["high_investment_rate"])
  calc,cash,hold,simple,inv=terms(p,d,issue,mat)
  pe=abs(p-calc);ie=None if inv is None else abs(q-inv)
  accepted.append({"term":k,"year":a.year,"issue":issue,"days":n,"cash":cash,"hold":hold,"simple":simple,"disc":d,"quoted_inv":q,"inv":inv,"perr":pe,"ierr":ie,"p_ok":pe<=D(".000001"),"i_ok":None if ie is None else ie<=D(".001"),"over_half":False if ybasis(issue) is None else D(n)>ybasis(issue)/2,"record_before":record<a,"reopening":row["reopening"]})
 for k in TERMS:
  for y in range(2021,2025):need(sum(r["term"]==k and r["year"]==y for r in accepted)>=45,"TARGET_COVERAGE")
 groups={k:{"all":summarize([r for r in accepted if r["term"]==k]),"years":{str(y):summarize([r for r in accepted if r["term"]==k and r["year"]==y]) for y in range(2021,2025)}} for k in TERMS}
 paired={}
 for k in TERMS:
  a={}
  for r in accepted:
   if r["term"]==k and r["simple"] is not None:a.setdefault(r["issue"],[]).append(float(r["simple"]))
  paired[k]={d:statistics.fmean(v) for d,v in a.items()}
 keys=sorted(set(paired[TERMS[0]])&set(paired[TERMS[1]]));need(len(keys)>=160,"COMMON_ISSUE_DATE_COVERAGE")
 diff=[paired["26-Week"][d]-paired["13-Week"][d] for d in keys]
 checks={"price_count":len(accepted),"price_fail":sum(not r["p_ok"] for r in accepted),"investment_checked":sum(r["i_ok"] is not None for r in accepted),"investment_fail":sum(r["i_ok"] is False for r in accepted)}
 return {"status":"ACTUAL_CONTRACTUAL_CASHFLOW_DESCRIPTION" if checks["price_fail"]==checks["investment_fail"]==0 else "HOLD_CONTRACT_RATE_MISMATCH","input_bill_rows":len(rows),"non_target_rows":len(rows)-len(accepted),"term_label_counts":counts,"target_rows":len(accepted),"groups":groups,"same_issue_date":{"n":len(keys),"mean_26_minus_13_simple_annual_percentage_points":statistics.fmean(diff),"min_difference":min(diff),"max_difference":max(diff),"negative":sum(x<0 for x in diff),"zero":sum(x==0 for x in diff),"positive":sum(x>0 for x in diff)},"checks":checks}
def control():
 # Treasury formula worked public regulatory examples; no actual acquisition.
 p,c,h,s,i=terms(D("99.559444"),D("7.930"),dt.date(1990,6,1),dt.date(1990,6,21))
 need(p==D("99.559444") and abs(i-D("8.076"))<D(".001"),"APPENDIX_EXAMPLE")
 p,c,h,s,i=terms(D("99"),D("0"),dt.date(2024,3,1),dt.date(2024,6,1));need(ybasis(dt.date(2024,3,1))==365 and ybasis(dt.date(2023,3,1))==366,"LEAP_YEAR")
 need(ybasis(dt.date(2024,2,29)) is None,"FEB29_HOLD")
 _,_,_,_,i=terms(D("92.265000"),D("7.65"),dt.date(1990,6,7),dt.date(1991,6,6));need(i>0,"QUADRATIC")
 return {"checks":4,"real_gets":0}
def run():
 b=time.perf_counter();c=time.process_time();receipt={"request":URL,"get_attempts":1}
 try:
  with urllib.request.build_opener(NoRedirect()).open(urllib.request.Request(URL,headers={"Accept":"application/json"}),timeout=45) as r:
   receipt.update({"http_status":r.status})
   need(r.status==200 and r.geturl()==URL,"HTTP_IDENTITY")
   raw=r.read(2_000_001)
  need(len(raw)<=2_000_000,"RESPONSE_LIMIT")
  receipt.update({"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()})
  j=json.loads(raw);m=j["meta"];data=j["data"];receipt.update({"meta_count":m.get("count"),"meta_total":m.get("total-count"),"meta_pages":m.get("total-pages"),"labels":m.get("labels"),"data_types":m.get("dataTypes")})
  need(set(m["labels"])==set(FIELDS),"META_SCHEMA")
  need(m["total-pages"]==1 and m["total-count"]==m["count"]==len(data) and 0<len(data)<=10000,"PAGINATION_HOLD")
  o=calc(data)
 except (OSError,ValueError,KeyError,TypeError,dec.InvalidOperation,urllib.error.HTTPError) as e:
  if isinstance(e,urllib.error.HTTPError):receipt["http_status"]=e.code
  o={"status":"HOLD","error_class":type(e).__name__,"reason":str(e) if isinstance(e,ValueError) and str(e).isupper() and len(str(e))<80 else "REDACTED"}
 o.update({"receipt":receipt,"resource":{"wall_sec":time.perf_counter()-b,"cpu_sec":time.process_time()-c,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},"raw_rows_public":0,"real_bids":0,"real_orders":0,"esa":False,"formal_oos":False})
 return o
if __name__=="__main__":
 if sys.argv[1:]==["--control"]:print(json.dumps(control(),sort_keys=True))
 elif sys.argv[1:]==["--execute"]:
  r=run();print(json.dumps(r,sort_keys=True,allow_nan=False));sys.exit(0 if r["status"].startswith("ACTUAL") else 1)
 else:raise SystemExit("MODE")
