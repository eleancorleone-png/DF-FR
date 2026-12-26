"""Private physical data catalog for DF-FR; aggregates only in stdout.
Inputs are fixed local manifests from ordinary authorized downloads.
"""
import argparse,hashlib,json,stat
from pathlib import Path
def main(base):
 entries=[]
 def check(path,record,source,kind):
  b=path.read_bytes();sha=hashlib.sha256(b).hexdigest()
  assert sha==record["sha256"] and len(b)==record["bytes"]
  assert stat.S_IMODE(path.stat().st_mode)==0o600 and stat.S_IMODE(path.parent.stat().st_mode)==0o700
  entries.append({"name":path.name,"source":source,"kind":kind,"sha256":sha,"bytes":len(b)})
 def j(p):return json.loads(p.read_text())
 bn=base/"df-fr-binance-official-private"
 acq=j(bn/"acquisition.json")
 check(bn/"BTCUSDT-1m-2026-12-20.zip",acq[1],acq[1]["url"],"binance-kline")
 for fn,kind in [("batch-acquisition.json","binance-kline"),("funding-acquisition.json","binance-funding-mark")]:
  for a in j(bn/fn):
   assert a["status"]=="PASS"
   check(bn/(a["name"]+".zip"),a,a["url"],kind)
 a=j(bn/"bookDepth-acquisition.json");check(bn/"bookDepth-2026-12-20.zip",a,a["source"],"binance-depth-bands")
 a=j(bn/"fundingRate-api-acquisition.json");check(bn/"fundingRate-with-settled-mark.json",a,a["url"],"binance-associated-mark")
 wd=base/"df-fr-binance-windows-private"
 for a in j(wd/"manifest.json"):check(wd/a["name"],a,a["url"],"binance-kline")
 kr=base/"df-fr-kraken-hourly-private";a=j(kr/"acquisition.json");check(kr/"ohlc.json",a,a["source"],"kraken-kline")
 hd=base/"df-fr-hydromancer-private";a=j(hd/"acquisition.json");check(hd/"candles-2025-11-18.parquet",a,a["source"],"hydromancer-candles")
 return {"status":"PASS_LOCAL_CATALOG_READBACK","files":len(entries),"bytes":sum(x["bytes"] for x in entries),"sources":entries,"raw_observations_in_output":0,"cross_session_future_reopen":"NOT_TESTED_FOR_NEW_FILES","scope":"local private data catalog; not formal market adequacy or provider storage guarantee"}
if __name__=="__main__":
 ap=argparse.ArgumentParser();ap.add_argument("root");p=ap.parse_args();print(json.dumps(main(Path(p.root)),indent=2,sort_keys=True))
