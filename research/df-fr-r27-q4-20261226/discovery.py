# Public metadata only, no market data download.
import urllib.request,urllib.parse,urllib.error,json,hashlib
base="https://api.cryptohftdata.com/v1/symbols";out=[]
for kind in ("orderbook","trades","mark_price","open_interest"):
 u=base+"?"+urllib.parse.urlencode({"exchange":"binance_futures","data_type":kind})
 try:
  with urllib.request.urlopen(u,timeout=20) as r:
   raw=r.read(512*1024+1)
   if len(raw)>512*1024:raise ValueError("CAP")
   d=json.loads(raw);symbols=d["symbols"]
   assert isinstance(symbols,list) and all(type(x)is str for x in symbols) and len(symbols)==len(set(symbols))==d["count"] and d["exchange"]=="binance_futures" and d["data_type"]==kind
   out.append({"type":kind,"http":r.status,"symbol_count":len(symbols),"BTCUSDT_listed":"BTCUSDT" in symbols,"ETHUSDT_listed":"ETHUSDT" in symbols,"metadata_keys":sorted(d),"response_sha256":hashlib.sha256(raw).hexdigest()})
 except urllib.error.HTTPError as e:
  out.append({"type":kind,"status":"STOP_HTTP","http":e.code});break
 except (ValueError,AssertionError,KeyError,OSError) as e:
  out.append({"type":kind,"status":"STOP_INVALID_OR_UNAVAILABLE","reason":type(e).__name__});break
print(json.dumps({"status":"DISCOVERY_ONLY","results":out,"coverage_per_symbol":"UNKNOWN","actual_dataset_calls":0},sort_keys=True))
