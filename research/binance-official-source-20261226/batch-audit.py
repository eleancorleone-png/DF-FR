"""Official Binance Vision local checksum and date/time validation; no raw data output."""
import csv,datetime as dt,hashlib,io,json,zipfile,argparse
from pathlib import Path
from decimal import Decimal
SPECS=[
 ("spot-BTC-1h-Nov","SPOT","BTCUSDT","2026-11-01",60,720,1000000),
 ("spot-ETH-1h-Nov","SPOT","ETHUSDT","2026-11-01",60,720,1000000),
 ("um-BTC-1m-Dec20","USD_M_PERP","BTCUSDT","2026-12-20",1,1440,1000)]
def audit(root,spec):
 name,kind,asset,start,minutes,n,unit=spec
 zpath=root/(name+".zip");raw=zpath.read_bytes();sha=hashlib.sha256(raw).hexdigest()
 assert sha==(root/(name+".CHECKSUM")).read_text().split()[0].lower()
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  names=z.namelist();assert len(names)==1 and z.testzip() is None and z.getinfo(names[0]).file_size<4*1024*1024
  with z.open(names[0]) as f:rows=list(csv.reader(io.TextIOWrapper(f,encoding="utf-8-sig")))
 header=not rows[0][0].isdigit()
 if header: rows=rows[1:]
 assert len(rows)==n and all(len(r)==12 for r in rows)
 base=int(dt.datetime.fromisoformat(start).replace(tzinfo=dt.timezone.utc).timestamp())*unit
 step=minutes*60*unit;times=[];zero=0
 for r in rows:
  t=int(r[0]);times.append(t);assert int(r[6])==t+step-1
  o,h,l,c,v,q,buy_base,buy_quote=map(Decimal,[r[i] for i in (1,2,3,4,5,7,9,10)])
  assert all(x.is_finite() for x in [o,h,l,c,v,q,buy_base,buy_quote])
  assert 0<l<=min(o,c)<=max(o,c)<=h and 0<=buy_base<=v and 0<=buy_quote<=q and int(r[8])>=0
  zero+=v==0
 assert times==[base+i*step for i in range(n)]
 return {"name":name,"market":kind,"symbol":asset,"rows":n,"timestamp_unit":"microseconds" if unit==1000000 else "milliseconds","interval_minutes":minutes,"first_day":start,"unique":len(set(times)),"gaps":0,"zero_volume_rows":zero,"header_present":header,"sha256":sha,"zip_bytes":len(raw),"published_checksum_verified":True,"status":"PASS_SCOPED"}
def main(root):return {"files":[audit(root,s) for s in SPECS],"raw_rows_public":0,"real_orders":0,"status":"PASS_SCOPED"}
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("directory");p=a.parse_args();print(json.dumps(main(Path(p.directory)),indent=2,sort_keys=True))
