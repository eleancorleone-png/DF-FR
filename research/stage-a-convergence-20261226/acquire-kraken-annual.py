"""Bounded official public historical data acquisition only."""
import datetime as dt,json,hashlib,time,urllib.request
from pathlib import Path
P=Path(__file__).resolve().parent
D=int(dt.datetime(2025,12,26,tzinfo=dt.timezone.utc).timestamp())
E=int(dt.datetime(2026,12,26,tzinfo=dt.timezone.utc).timestamp())
H=3600
out=P/"kraken-annual-private";out.mkdir(mode=0o700,exist_ok=False)
def fetch(url,p):
    with urllib.request.urlopen(url,timeout=45) as r:
        assert r.status==200;b=r.read(15000001);assert len(b)<=15000000
    with p.open("xb") as f:f.write(b)
    return json.loads(b),hashlib.sha256(b).hexdigest()
records=[]
# Existing BTC funding exact previous fetch, ETH distinct official source.
j,h=fetch("https://futures.kraken.com/derivatives/api/v3/historical-funding-rates?symbol=PF_ETHUSD",out/"PF_ETHUSD-funding.json")
assert j["result"]=="success";records.append({"symbol":"PF_ETHUSD","kind":"funding","file":"PF_ETHUSD-funding.json","sha256":h,"rows":len(j["rates"])})
print("PF_ETHUSD funding rows",len(j["rates"]),flush=True)
for asset in ("PF_XBTUSD","PF_ETHUSD"):
 for kind in ("trade","mark","spot"):
  cursor=D;pages=0;seen=set()
  while cursor<E and pages<10:
   pages+=1;name=f"{asset}-{kind}-{pages:02d}.json"
   u=f"https://futures.kraken.com/api/charts/v1/{kind}/{asset}/1h?from={cursor}&to={E-1}&count={min(2000,(E-cursor)//H)}"
   try:j,h=fetch(u,out/name)
   except Exception as ex:
    records.append({"symbol":asset,"kind":kind,"status":"FETCH_STOPPED","error_type":type(ex).__name__});print(asset,kind,"stopped",type(ex).__name__,flush=True);break
   cc=j.get("candles",[]);times=[int(x["time"])//1000 for x in cc]
   assert times==sorted(times) and len(times)==len(set(times)) and all(cursor<=t<E and t%H==0 and t not in seen for t in times)
   records.append({"symbol":asset,"kind":kind,"file":name,"sha256":h,"rows":len(times),"more_candles":j.get("more_candles"),"first_utc":times[0] if times else None,"last_utc":times[-1] if times else None})
   seen.update(times)
   if not times:break
   cursor=times[-1]+H
   print(asset,kind,pages,"rows",len(times),"cumulative",len(seen),"more",j.get("more_candles"),flush=True)
   if not j.get("more_candles") and cursor<E:
    # API count can limit even when it reports no more for a page; don't assume coverage.
    # Advance documented time cursor if response was full count, otherwise stop and report gap.
    if len(times)<min(2000,(E-(times[0]))//H):break
   time.sleep(2)
  print(asset,kind,"unique",len(seen),"pages",pages,flush=True)
  (out/"manifest.json").write_text(json.dumps(records,sort_keys=True,indent=2))
