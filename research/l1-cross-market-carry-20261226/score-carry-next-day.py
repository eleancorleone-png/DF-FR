"""Score an already frozen single future day using public-only completed market data."""
import hashlib,json,datetime as dt,urllib.request,importlib.util
from pathlib import Path
from decimal import Decimal as D
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("components",P/"carry-day-components.py");C=importlib.util.module_from_spec(spec);spec.loader.exec_module(C)
PIN="7afc5496e94a856d96a99609caea51290086590314b129ff8a7859459dd4bca9"
H=3600000
def fetch(name,url,data=None):
    target=P/name
    if target.exists():raise ValueError("immutable result file already exists")
    body=json.dumps(data).encode() if data else None
    req=urllib.request.Request(url,data=body,headers={"Content-Type":"application/json"} if body else {},method="POST" if body else "GET")
    with urllib.request.urlopen(req,timeout=25) as r:
        assert r.status==200;raw=r.read(4*1024*1024)
    j=json.loads(raw)
    with target.open("xb") as f:f.write(raw)
    return j,hashlib.sha256(raw).hexdigest()
def main():
    raw=(P/"carry-next-day-20261227-private.json").read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN
    plan=json.loads(raw);assert plan["status"]=="FROZEN_BEFORE_TARGET"
    st=dt.datetime.fromisoformat(plan["target_start_utc"]);et=dt.datetime.fromisoformat(plan["target_end_utc"])
    assert dt.datetime.fromisoformat(plan["created_utc"])<st<et<=dt.datetime.now(dt.timezone.utc)
    assert (et-st).total_seconds()==86400
    start=int(st.timestamp()*1000);end=int(et.timestamp()*1000)
    results=[];digests={}
    for coin,pair in (("BTC","XBTUSD"),("ETH","ETHUSD")):
        sp,sph=fetch(f"carry-target-{coin}-spot-private.json",f"https://api.kraken.com/0/public/OHLC?pair={pair}&interval=1440&since={start//1000}")
        assert not sp["error"];keys=[k for k in sp["result"] if k!="last"];assert len(keys)==1
        rows=[r for r in sp["result"][keys[0]][:-1] if r[0]*1000==start];assert len(rows)==1
        so,sc=rows[0][1],rows[0][4];assert D(rows[0][6])>0 and rows[0][7]>0
        pc,pch=fetch(f"carry-target-{coin}-perp-private.json","https://api.hyperliquid.xyz/info",{"type":"candleSnapshot","req":{"coin":coin,"interval":"1h","startTime":start,"endTime":end-1}})
        pc=sorted(pc,key=lambda r:r["t"]);assert len(pc)==24 and [r["t"] for r in pc]==list(range(start,end,H))
        assert all(r["s"]==coin and r["i"]=="1h" and r["T"]<end and D(r["v"])>0 for r in pc)
        fr,frh=fetch(f"carry-target-{coin}-funding-private.json","https://api.hyperliquid.xyz/info",{"type":"fundingHistory","coin":coin,"startTime":start+H,"endTime":end-1})
        fr=sorted(fr,key=lambda r:r["time"]);assert len(fr)==23 and [r["time"]//H*H for r in fr]==list(range(start+H,end,H))
        assert all(r.get("coin")==coin and 0<=r["time"]%H<=1000 and D(r["fundingRate"]).is_finite() for r in fr)
        actual=C.calc(so,sc,pc[0]["o"],pc[-1]["c"],[(pc[i]["c"],fr[i]["fundingRate"]) for i in range(23)])
        digests[coin]={"spot":sph,"perp":pch,"funding":frh}
        row={"asset":coin,"actual":actual,"errors":{}}
        for k,p in plan["predictions"][coin]["forecasts"].items():
            a=D(actual[k]);m=D(p["median"]);row["errors"][k]={"absolute_error":str(abs(a-m)),"within_prior_empirical_10_90":D(p["empirical_p10"])<=a<=D(p["empirical_p90"])}
        results.append(row)
    private={"forecast_sha256":PIN,"target_start_utc":st.isoformat(),"target_end_utc":et.isoformat(),"results":results,"source_sha256":digests}
    (P/"carry-target-score-private.json").write_text(json.dumps(private,sort_keys=True,indent=2))
    keys=("basis","funding","gross","net4_5bp","net10bp")
    agg={k:{"mean_absolute_error":float(sum(D(r["errors"][k]["absolute_error"]) for r in results)/len(results)),"covered_count":sum(r["errors"][k]["within_prior_empirical_10_90"] for r in results),"actual_positive_count":sum(D(r["actual"][k])>0 for r in results)} for k in keys}
    public={"status":"L1_ACTUAL_PROSPECTIVE_DAILY_CARRY_COMPONENT_PROXY","forecast_sha256":PIN,"target_start_utc":st.isoformat(),"target_end_utc":et.isoformat(),"asset_count":len(results),"actual_funding_events_each":23,"aggregate_metrics":agg,"source_sha256":digests,"private_score_sha256":hashlib.sha256((P/"carry-target-score-private.json").read_bytes()).hexdigest(),"real_orders":0,"raw_rows_public":0,"qualified_strategies":0,"scope":"One pre-target frozen day, two correlated asset outcomes. Price/funding and friction proxies, no mark or actual fee, borrowing, custody, execution or profitability qualification. Not a holding-time policy."}
    (P/"carry-target-score-public.json").write_text(json.dumps(public,sort_keys=True,indent=2))
    print(json.dumps(public,sort_keys=True,indent=2))
if __name__=="__main__":main()
