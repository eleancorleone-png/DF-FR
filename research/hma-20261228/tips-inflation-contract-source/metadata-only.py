import json,hashlib,urllib.parse,urllib.request,urllib.error,pathlib,time
base="https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/"
endpoints=("auctions_query","tips_cpi_data_summary","tips_cpi_data_detail")
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):return None
op=urllib.request.build_opener(NoRedirect())
out={}
for ep in endpoints:
 q=urllib.parse.urlencode({"filter":"record_date:lt:1900-01-01","page[size]":"1","page[number]":"1"})
 url=base+ep+"?"+q
 r={"endpoint":ep,"url":url,"attempts":1}
 try:
  with op.open(urllib.request.Request(url,headers={"Accept":"application/json"}),timeout=45) as response:
   r["http_status"]=response.status
   assert response.status==200 and response.geturl()==url
   b=response.read(1000001)
  assert len(b)<=1000000
  r.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
  x=json.loads(b);m=x["meta"]
  r["count"]=m.get("count");r["total_count"]=m.get("total-count");r["pages"]=m.get("total-pages")
  if x.get("data")!=[] or r["count"]!=0 or r["total_count"]!=0:
   r["status"]="HOLD_NONZERO_DATA";out[ep]=r;break
  r.update(status="PASS_EMPTY_SCHEMA_ONLY",labels=m.get("labels"),data_types=m.get("dataTypes"))
 except Exception as e:
  r["status"]="HOLD_METADATA";r["exception"]=type(e).__name__
  if isinstance(e,urllib.error.HTTPError):r["http_status"]=e.code
 out[ep]=r
print(json.dumps(out,sort_keys=True,indent=2))
