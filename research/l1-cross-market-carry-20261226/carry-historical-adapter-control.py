"""Prior completed 2026-12-25 official source adapter control, not prospective score."""
import importlib.util,datetime as dt,json,hashlib
from pathlib import Path
from decimal import Decimal as D
P=Path(__file__).resolve().parent
def imp(n,f):
 s=importlib.util.spec_from_file_location(n,P/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
S=imp("scorer","score-carry-next-day.py");K=imp("kraken","kraken-pair-transfer.py")
dates,spot=K.unpack();day=dt.date(2026,12,25);i=dates.index(day);start=int(dt.datetime.combine(day,dt.time(),tzinfo=dt.timezone.utc).timestamp()*1000);H=3600000;end=start+24*H
assert end<=dt.datetime.now(dt.timezone.utc).timestamp()*1000
rows=[]
for a,coin in enumerate(("BTC","ETH")):
    pc,pch=S.fetch(f"carry-adapter-control-{coin}-perp-private.json","https://api.hyperliquid.xyz/info",{"type":"candleSnapshot","req":{"coin":coin,"interval":"1h","startTime":start,"endTime":end-1}})
    pc=sorted(pc,key=lambda r:r["t"]);assert len(pc)==24 and [r["t"] for r in pc]==list(range(start,end,H))
    assert all(r["s"]==coin and r["i"]=="1h" and r["T"]<end and D(r["v"])>0 for r in pc)
    fr,frh=S.fetch(f"carry-adapter-control-{coin}-funding-private.json","https://api.hyperliquid.xyz/info",{"type":"fundingHistory","coin":coin,"startTime":start+H,"endTime":end-1})
    fr=sorted(fr,key=lambda r:r["time"]);assert len(fr)==23 and [r["time"]//H*H for r in fr]==list(range(start+H,end,H))
    assert all(r.get("coin")==coin and 0<=r["time"]%H<=1000 and D(r["fundingRate"]).is_finite() for r in fr)
    c=S.C.calc(str(spot[a][i][0]),str(spot[a][i][1]),pc[0]["o"],pc[-1]["c"],[(pc[k]["c"],fr[k]["fundingRate"]) for k in range(23)])
    assert c==S.C.calc(str(spot[a][i][0]),str(spot[a][i][1]),pc[0]["o"],pc[-1]["c"],[(pc[k]["c"],fr[k]["fundingRate"]) for k in range(23)])
    rows.append({"asset":coin,"perp_completed_hours":len(pc),"funding_events_after_entry":len(fr),"max_funding_offset_ms":max(x["time"]%H for x in fr),"perp_source_sha256":pch,"funding_source_sha256":frh,"component":c})
j={"status":"L1_ACTUAL_PAST_DAY_ADAPTER_CONTROL_ONLY","date":"2026-12-25","rows":rows,"actual_future_target_fetched":False,"forecast_evaluated":False,"raw_rows_public":0,"real_orders":0,"qualified_strategies":0,"scope":"Prior completed day public official source schema and timestamp alignment, deterministic component calculation, not scoring a prediction or a trading result. Same prior Kraken private captured daily data. Actual future target preserved."}
(P/"carry-historical-adapter-control-summary.json").write_text(json.dumps(j,sort_keys=True,indent=2))
print(j['status'],[(r['asset'],r['perp_completed_hours'],r['funding_events_after_entry'],r['max_funding_offset_ms']) for r in rows])
