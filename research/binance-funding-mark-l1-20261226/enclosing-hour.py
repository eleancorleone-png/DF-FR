"""L1 alternate mark proxy association by enclosing hour, preserving raw offset.
Only a descriptive approximation; no exact settlement reference or strategy use.
"""
from pathlib import Path
import argparse,hashlib,zipfile,io,csv,json,collections
from decimal import Decimal,localcontext
def read(root,name,sha):
 b=(root/(name+".zip")).read_bytes();assert hashlib.sha256(b).hexdigest()==sha
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  with z.open(z.namelist()[0]) as f:return list(csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig")))
def run(root):
 fr=read(root,"um-BTC-funding-Nov","984610400ab023b5f275c6cb8fcc748270d56738524f70809111349d462fe6d2")
 mr=read(root,"um-BTC-mark-1h-Nov","d70aa5a282b213d105f073af96a99369a88b53c756c5acd790872acd139876d9")
 mp={int(r["open_time"]):Decimal(r["open"]) for r in mr};off=collections.Counter();rows=[]
 for r in fr:
  t=int(r["calc_time"]);h=t//3600000*3600000;offset=t-h;off[offset]+=1
  if h in mp:rows.append((t,h,offset,Decimal(r["last_funding_rate"]),mp[h]))
 assert len({t for t,*_ in rows})==len(rows)
 with localcontext() as ctx:
  ctx.prec=40
  total=sum((-price*rate for _,_,_,rate,price in rows),Decimal(0))
  fmt=lambda x:str(x.quantize(Decimal("0.00000001")))
  return {"id":"BINANCE-FUNDING-MARK-ENCLOSING-HOUR-PROXY","total_events":len(fr),"associated":len(rows),"exact_timestamp":off[0],"positive_offset_count":sum(v for k,v in off.items() if k>0),"offset_ms_distribution":dict(sorted(off.items())),"maximum_offset_ms":max(off),"proxy_long_per_one_base_unit_quote":fmt(total),"proxy_short_per_one_base_unit_quote":fmt(-total),"unmatched":len(fr)-len(rows),"not_exact_settlement":True,"raw_rows_public":0,"real_orders":0}
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("directory");p=a.parse_args();print(json.dumps(run(Path(p.directory)),indent=2,sort_keys=True))
