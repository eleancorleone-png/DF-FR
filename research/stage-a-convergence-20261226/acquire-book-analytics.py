"""Fixed, bounded public historical orderbook analytics queries."""
import datetime as dt,hashlib,json,pathlib,time,urllib.request
P=pathlib.Path(__file__).resolve().parent
periods={"calibration":("2026-07-10","2026-07-24"),"validation":("2026-09-10","2026-09-24")}
rows=[]
for label,(s,e) in periods.items():
 start=int(dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp());end=int(dt.datetime.fromisoformat(e).replace(tzinfo=dt.timezone.utc).timestamp())
 for asset in ("PF_XBTUSD","PF_ETHUSD"):
  name=f"kraken-{asset}-analytics-{label}-private.json"
  u=f"https://futures.kraken.com/api/charts/v1/analytics/{asset}/orderbook?since={start}&interval=3600&to={end-1}"
  try:
   with urllib.request.urlopen(u,timeout=35) as r:
    assert r.status==200;b=r.read(5000001);assert len(b)<=5000000
   j=json.loads(b);x=j["result"];t=x["timestamp"];assert t==sorted(t) and len(set(t))==len(t) and all(start<=k<end and k%3600==0 for k in t)
   with (P/name).open("xb") as f:f.write(b)
   z={"period":label,"asset":asset,"file":name,"rows":len(t),"sha256":hashlib.sha256(b).hexdigest(),"more":x["more"],"first":t[0] if t else None,"last":t[-1] if t else None};rows.append(z);print(z,flush=True)
  except Exception as ex:
   rows.append({"period":label,"asset":asset,"status":"STOPPED","error":type(ex).__name__,"http_status":getattr(ex,"code",None)});print(label,asset,type(ex).__name__,getattr(ex,"code",None),flush=True)
  time.sleep(2)
(P/"book-analytics-acquisition.json").write_text(json.dumps(rows,sort_keys=True,indent=2))
