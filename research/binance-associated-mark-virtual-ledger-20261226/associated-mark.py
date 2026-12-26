"""Validate actual fundingRate history against Vision archive and compare mark proxies.
All data remains private; deterministic aggregate research only.
"""
from pathlib import Path
from decimal import Decimal,localcontext
import argparse,csv,hashlib,io,json,zipfile
PINS={"archive":"984610400ab023b5f275c6cb8fcc748270d56738524f70809111349d462fe6d2","mark":"d70aa5a282b213d105f073af96a99369a88b53c756c5acd790872acd139876d9","api":"725c75a01937c9f43fa5afae9d8a1637bb5185f84b445bfa982d3a0f69132072"}
def csvzip(path,pin):
 b=path.read_bytes();assert hashlib.sha256(b).hexdigest()==pin
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  with z.open(z.namelist()[0]) as f:return list(csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig")))
def run(root):
 a=csvzip(root/"um-BTC-funding-Nov.zip",PINS["archive"])
 m=csvzip(root/"um-BTC-mark-1h-Nov.zip",PINS["mark"])
 b=(root/"fundingRate-with-settled-mark.json").read_bytes();assert hashlib.sha256(b).hexdigest()==PINS["api"];api=json.loads(b)
 assert len(a)==len(api)==90
 rates={int(x["calc_time"]):Decimal(x["last_funding_rate"]) for x in a}
 marks={int(x["open_time"]):Decimal(x["open"]) for x in m}
 ar={};types={}
 for x in api:
  assert x["symbol"]=="BTCUSDT" and type(x["fundingTime"]) is int
  t=x["fundingTime"];r=Decimal(x["fundingRate"]);p=Decimal(x["markPrice"])
  assert t not in ar and r.is_finite() and p.is_finite() and p>0
  k=x.get("rateType","UNKNOWN");types[k]=types.get(k,0)+1
  ar[t]=(r,p)
 matched=set(rates)&set(ar)
 rate_match=sum(rates[t]==ar[t][0] for t in matched)
 with localcontext() as ctx:
  ctx.prec=40
  # Funding charge associated mark supplied by official history endpoint, not actual account settlement.
  true_long=sum((-ar[t][0]*ar[t][1] for t in matched),Decimal(0))
  proxy=sum((-ar[t][0]*marks[t//3600000*3600000] for t in matched),Decimal(0))
  differences=[abs(ar[t][1]-marks[t//3600000*3600000]) for t in matched]
  fmt=lambda x: str(x.quantize(Decimal("0.00000001")))
  return {"id":"BINANCE-OFFICIAL-FUNDING-ASSOCIATED-MARK","api_rows":len(api),"archive_rows":len(a),"exact_timestamp_matches":len(matched),"exact_rate_matches":rate_match,"rate_types":types,"all_match":len(matched)==rate_match==90,
   "api_associated_mark_accounting_long_one_base_unit_quote":fmt(true_long),"short_one_base_unit_quote":fmt(-true_long),
   "enclosing_hour_open_proxy_long":fmt(proxy),"proxy_minus_associated_mark_cashflow":fmt(proxy-true_long),
   "marks_differ_count":sum(x!=0 for x in differences),"max_abs_mark_proxy_difference_quote_units":fmt(max(differences)),
   "raw_rows_public":0,"real_orders":0,"input_pins":PINS,
   "scope":"actual official historical funding-time/rate/associated-mark record; virtual hypothetical fixed base unit only; no actual account posting, fees, margin or strategy efficacy"}
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("directory");a=p.parse_args();print(json.dumps(run(Path(a.directory)),indent=2,sort_keys=True))
