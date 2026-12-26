"""Generalize previous read-only research match to two-asset input and immutable refusal."""
import json,hashlib,sqlite3,datetime as dt,re
from decimal import Decimal as D
from pathlib import Path
P=Path(__file__).resolve().parent
def sha(raw):return hashlib.sha256(raw).hexdigest()
def can(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
manifest=(P/"joint-research-manifest.json").read_bytes()
assert sha(manifest)=="05fa062f7d438be91e44dea9a40672901e19a491aa1139c839f5607067fc7616"
assets=json.loads(manifest)
acq=json.loads((P/"joint-acquisition-private.json").read_bytes())
def get(k):
    a=acq["records"][k];b=(P/a["file"]).read_bytes();assert sha(b)==a["sha256"]
    assert dt.datetime.fromisoformat(a["started_utc"])<=dt.datetime.fromisoformat(a["received_utc"])
    return json.loads(b)
H=3600000;cut=acq["cutoff_ms"];results={};book_times=[];receive=[]
for a in ("BTC","ETH"):
    cs=get(a+"_candles");bk=get(a+"_book");at=dt.datetime.fromisoformat(acq["records"][a+"_book"]["received_utc"]);receive.append(at)
    expected=list(range(cut-200*H,cut,H));obs=sorted(int(x["t"]) for x in cs)
    assert len(obs)==len(set(obs)) and all(x["s"]==a and x["i"]=="1h" and int(x["T"])<cut and D(x["c"])>0 for x in cs)
    assert bk["coin"]==a and 1<=len(bk["levels"][0])<=20 and 1<=len(bk["levels"][1])<=20
    bids,asks=[[(D(x["px"]),D(x["sz"])) for x in s] for s in bk["levels"]]
    assert all(p>0 and q>0 for p,q in bids+asks) and bids==sorted(bids,reverse=True) and asks==sorted(asks) and bids[0][0]<asks[0][0]
    bt=int(bk["time"]);book_times.append(bt);age=at.timestamp()*1000-bt
    results[a]={"candles_completed":len(cs),"candles_complete":obs==expected,"book_age_ms":round(age,3),"book_fresh":0<=age<=5000,"book_levels":[len(bids),len(asks)]}
cx=get("context");assert isinstance(cx,list) and len(cx)==2
uni=cx[0]["universe"];ctx=cx[1];assert len(uni)==len(ctx)
context={}
for a in ("BTC","ETH"):
    idx=[i for i,y in enumerate(uni) if y["name"]==a];assert len(idx)==1
    z=ctx[idx[0]];oracle=D(z["oraclePx"]);mark=D(z["markPx"]);funding=D(z["funding"])
    assert oracle>0 and mark>0 and funding.is_finite()
    context[a]={"oraclePx":str(oracle),"markPx":str(mark),"funding":str(funding)}
(P/"joint-context-btc-eth-private.json").write_text(can(context))
skew=max(book_times)-min(book_times)
joint=all(x["candles_complete"] and x["book_fresh"] for x in results.values()) and skew<=10000
known_by=min(receive)
def match(x):
    assert set(x)=={"id","venue","instruments","kind","qualified","ref","path","content_blob_sha","known_at"}
    assert x["qualified"] is False and re.fullmatch("[0-9a-f]{40}",x["ref"]) and re.fullmatch("[0-9a-f]{40}",x["content_blob_sha"])
    if set(x["instruments"])!={"BTC","ETH"} or len(x["instruments"])!=2:return "OUT_OF_SCOPE"
    if dt.datetime.fromisoformat(x["known_at"])>known_by:return "NOT_YET_KNOWN"
    if x["venue"]=="HYPERLIQUID_PERP":return "MATCHED_NEGATIVE_RESEARCH_ONLY"
    if x["venue"]=="CROSS_VENUE_RESEARCH":return "CONTEXT_ONLY_NOT_EXECUTABLE"
    return "OUT_OF_SCOPE"
matches=[{"id":x["id"],"disposition":match(x)} for x in assets]
assert len(matches)==3 and all(x["disposition"]!="QUALIFIED" for x in matches)
controls=0
for bad in (assets[0]|{"qualified":True},assets[0]|{"ref":"invalid"}):
    try:match(bad)
    except AssertionError:controls+=1
    else:raise AssertionError("bad asset")
assert match(assets[0]|{"instruments":["BTC"]})=="OUT_OF_SCOPE";controls+=1
assert match(assets[0]|{"known_at":(known_by+dt.timedelta(seconds=1)).isoformat()})=="NOT_YET_KNOWN";controls+=1
decision="NO_ELIGIBLE_STRATEGY" if joint else "JOINT_INPUT_UNAVAILABLE_AND_NO_ELIGIBLE_STRATEGY"
obs={"manifest_sha256":sha(manifest),"sources":{k:v["sha256"] for k,v in acq["records"].items()},"book_received_utc":[x.isoformat() for x in receive],"market_state":results,"book_server_time_skew_ms":skew,"joint_input_available":joint,"dispositions":matches,"decision":decision,"virtual_orders":0,"real_orders":0}
db=sqlite3.connect(P/"joint-refusal-private.sqlite");db.execute("create table if not exists record(kind text,id text,payload text,primary key(kind,id))")
new=dup=0
with db:
    for k,p in [*(("asset",x) for x in assets),("observation",obs)]:
        payload=can(p);i=p["id"] if k=="asset" else sha(payload.encode())
        old=db.execute("select payload from record where kind=? and id=?",(k,i)).fetchone()
        if old is None:db.execute("insert into record values(?,?,?)",(k,i,payload));new+=1
        elif old==(payload,):dup+=1
        else:raise ValueError("IMMUTABLE_CONFLICT")
assert db.execute("select count(*) from record").fetchone()==(4,);db.close()
j={"status":"L1_ACTUAL_JOINT_CURRENT_RESEARCH_REFUSAL","observation":obs,"context_oracle_mark_absolute_difference_bps":{a:float(abs(D(c["markPx"])/D(c["oraclePx"])-1)*10000) for a,c in context.items()},"context_received_utc":acq["records"]["context"]["received_utc"],"negative_controls":controls,"new":new,"duplicates":dup,"raw_rows_public":0,"real_orders":0,"qualified_strategies":0,"scope":"Two independently received public book/candle observations, explicit joint skew and freshness diagnostics, current mark/oracle context not synchronized exact funding settlement. Actual new negative research and scope rejection; immutable local record, no live/virtual order call or formal registry qualification."}
print(json.dumps(j,sort_keys=True,indent=2))
