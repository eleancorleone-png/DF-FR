"""Actual current public observation to scoped research-only assets and explicit no-eligible refusal.
No live or simulated order call, no strategy promotion; identity controls and immutable local replay.
"""
import json,hashlib,sqlite3,datetime as dt,re
from pathlib import Path
from decimal import Decimal as D
P=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
manifest=(P/"current-hl-research-manifest.json").read_bytes();assert sha(manifest)=="b07c215c57d5d60ee561e65f599d6e225074497bf6b7351fe10f9831b28d402d";assets=json.loads(manifest)
a=json.loads((P/"current-hl-acquisition.json").read_text());venue="HYPERLIQUID_PERP";instrument="BTC"
def get(name,k):
 raw=(P/name).read_bytes();assert sha(raw)==a[k]["sha256"];return json.loads(raw)
book=get("current-hl-book-private.json","book");candles=get("current-hl-candle-private.json","candle");cut=a["cutoff_ms"];H=3600000
at=dt.datetime.fromisoformat(a["book"]["received_utc"]);started=dt.datetime.fromisoformat(a["book"]["started_utc"]);assert started<=at
vtime=int(book["time"]);age=at.timestamp()-vtime/1000
bids,asks=book["levels"];assert book["coin"]=="BTC" and 1<=len(bids)<=20 and 1<=len(asks)<=20
b=[(D(x["px"]),D(x["sz"])) for x in bids];ask=[(D(x["px"]),D(x["sz"])) for x in asks]
assert all(p>0 and q>0 for p,q in b+ask) and b==sorted(b,reverse=True) and ask==sorted(ask) and b[0][0]<ask[0][0]
expected=list(range(cut-200*H,cut,H));observed=sorted(int(x["t"])for x in candles);assert len(observed)==len(set(observed));assert all(x["s"]=="BTC" and x["i"]=="1h" and int(x["T"])<cut and D(x["c"])>0 for x in candles)
complete=observed==expected;fresh=0<=age<=5
state=dict(candles_completed=len(candles),expected_candles=200,complete=complete,book_fresh=fresh,book_age_ms=round(age*1000,3),bid_levels=len(b),ask_levels=len(ask),status="OBSERVED_AVAILABLE" if fresh and complete else "INPUT_UNAVAILABLE")
if complete:
 c=sorted(candles,key=lambda x:x["t"]);state["lagged_completed_hour_close_direction"]="UP" if D(c[-1]["c"])>D(c[-2]["c"]) else "DOWN" if D(c[-1]["c"])<D(c[-2]["c"]) else "FLAT"
else:state["lagged_completed_hour_close_direction"]="UNKNOWN"
mid=(b[0][0]+ask[0][0])/2;state["spread_observed_bps"]=str((ask[0][0]-b[0][0])/mid*10000) if fresh else "UNKNOWN"
def match(asset):
 assert set(asset)=={"id","venue","instrument","kind","qualified","ref","path","content_blob_sha","known_at"} and asset["qualified"] is False
 assert re.fullmatch("[0-9a-f]{40}",asset["ref"]) and re.fullmatch("[0-9a-f]{40}",asset["content_blob_sha"])
 if (asset["venue"],asset["instrument"])!=(venue,instrument):return "OUT_OF_SCOPE"
 if dt.datetime.fromisoformat(asset["known_at"])>at:return "NOT_YET_KNOWN"
 if asset["kind"]=="WAITING_FOR_TARGET":return "PENDING_RESEARCH_ONLY"
 return "MATCHED_RESEARCH_ONLY"
dispositions=[dict(id=x["id"],state=match(x)) for x in assets]
assert sum(x["state"]=="OUT_OF_SCOPE" for x in dispositions)==1 and sum(x["state"]=="PENDING_RESEARCH_ONLY" for x in dispositions)==1
assert all(x["state"]!="QUALIFIED" for x in dispositions)
ctrl=0
for bad in (assets[0]|{"qualified":True},assets[0]|{"ref":"invalid"}):
 try:match(bad)
 except AssertionError:ctrl+=1
 else:raise AssertionError("invalid asset accepted")
assert match(assets[0]|{"known_at":(at+dt.timedelta(seconds=1)).isoformat()})=="NOT_YET_KNOWN";ctrl+=1
observation=dict(venue=venue,instrument=instrument,received_utc=at.isoformat(),source_book_sha=a["book"]["sha256"],source_candle_sha=a["candle"]["sha256"],asset_manifest_sha256=sha(manifest),state=state,dispositions=dispositions,decision="NO_ELIGIBLE_STRATEGY" if state["status"]=="OBSERVED_AVAILABLE" else "INPUT_UNAVAILABLE_AND_NO_ELIGIBLE_STRATEGY",virtual_orders=0,real_orders=0)
db=sqlite3.connect(P/"current-hl-market-research-match-private.sqlite");db.execute("create table if not exists record(kind text,id text,payload text,primary key(kind,id))");new=dup=0
with db:
 for k,p in [*(("asset",x) for x in assets),("observation_decision",observation)]:
  payload=canon(p);i=p["id"] if k=="asset" else sha(payload.encode());old=db.execute("select payload from record where kind=? and id=?",(k,i)).fetchone()
  if old is None:db.execute("insert into record values(?,?,?)",(k,i,payload));new+=1
  elif old==(payload,):dup+=1
  else:raise ValueError("IMMUTABLE_CONFLICT")
assert db.execute("select count(*) from record").fetchone()==(6,);db.close()
print(json.dumps(dict(status="L1_ACTUAL_CURRENT_RESEARCH_MATCH_AND_REFUSAL",source_book_sha=a["book"]["sha256"],source_candle_sha=a["candle"]["sha256"],observation_received_utc=at.isoformat(),book_age_ms=state["book_age_ms"],book_fresh=fresh,candles_complete=complete,candles_completed=len(candles),book_levels=[len(b),len(ask)],scope_matches=sum(x["state"]=="MATCHED_RESEARCH_ONLY" for x in dispositions),pending=sum(x["state"]=="PENDING_RESEARCH_ONLY" for x in dispositions),out_of_scope=sum(x["state"]=="OUT_OF_SCOPE" for x in dispositions),controls=ctrl,decision=observation["decision"],qualified_strategies=0,new=new,duplicates=dup,raw_rows_public=0,virtual_orders=0,real_orders=0,scope="Actual public current book/candles, source provenance and fixed research evidence verified before observation. Correct no-eligible refusal, no claim production-authoritative registry, no trading or profitability."),sort_keys=True,indent=2))
