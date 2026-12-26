"""Research-only typed asset catalog and actual-observation scope matching.
Uses real local evidence pins; cannot grant qualification or execute orders.
"""
import json,hashlib,sqlite3,datetime as dt,re
from pathlib import Path
P=Path(__file__).resolve().parent;K=P.parent/"df-fr-kraken-hourly-private"
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def sha(x):return hashlib.sha256(x).hexdigest()
def ro(p):return sqlite3.connect(p.resolve().as_uri()+"?mode=ro",uri=True)
def pinned(path,expected):
    raw=path.read_bytes();assert sha(raw)==expected;return json.loads(raw)
def stable_asset():
    neg=pinned(P/"binance-current-research-asset.json","7a1e161671fc756b13b66e4e3597a2d870473285d7bb3a69a6a0a1d6a12be77d")
    kr=pinned(K/"observation-research-asset.json","f6b22518d694c14489ea2a10400db789485625ecb5f23f2c9d8ac57a742897ab")
    fund=pinned(P/"funding-20261226-1600-private-forecast.json","c520b0d979861761fcb34cfa2ba6d8de74f676898100dea40e56d388a27d0104")
    var=pinned(K/"prospective-variance-20261227-private.json","60dff69b00d84fa540d774b89b9b5b69bbd8ce88f432904d77c6efe09a87b1fe")
    assert neg["esa_qualified"] is False and kr["esa_qualified"] is False
    return [
      dict(id=neg["asset_id"],venue=neg["venue"],instrument=neg["instrument"],kind="NEGATIVE_SCREEN",status="RESEARCH_ONLY",qualified=False,evidence_pin="7a1e161671fc756b13b66e4e3597a2d870473285d7bb3a69a6a0a1d6a12be77d",available_at=None),
      dict(id=kr["id"],venue=kr["venue"],instrument=kr["instrument"],kind="VARIANCE_PROXY",status="RESEARCH_ONLY",qualified=False,evidence_pin="f6b22518d694c14489ea2a10400db789485625ecb5f23f2c9d8ac57a742897ab",available_at=None),
      dict(id="RKA-BTCUSDT-FUNDING-PROSPECTIVE",venue="BINANCE_USDM",instrument="BTCUSDT",kind="FUNDING_FORECAST",status="WAITING_FOR_TARGET",qualified=False,evidence_pin="c520b0d979861761fcb34cfa2ba6d8de74f676898100dea40e56d388a27d0104",available_at=fund["frozen_at_utc"]),
      dict(id="RKA-KRAKEN-VARIANCE-PROSPECTIVE",venue="KRAKEN_SPOT",instrument="XBTUSD",kind="VARIANCE_FORECAST",status="WAITING_FOR_TARGET",qualified=False,evidence_pin="60dff69b00d84fa540d774b89b9b5b69bbd8ce88f432904d77c6efe09a87b1fe",available_at=var["frozen_at_utc"])
    ]
def check(a):
    if set(a)!={"id","venue","instrument","kind","status","qualified","evidence_pin","available_at"} or a["qualified"] is not False or a["status"] not in ("RESEARCH_ONLY","WAITING_FOR_TARGET") or not re.fullmatch("[0-9a-f]{64}",a["evidence_pin"]):raise ValueError("RESEARCH_ASSET_SCHEMA_OR_QUALIFICATION")
def match(assets,venue,instrument,observed_time):
    at=dt.datetime.fromisoformat(observed_time)
    results=[]
    for a in assets:
        check(a)
        if (venue,instrument)!=(a["venue"],a["instrument"]):decision="OUT_OF_SCOPE"
        elif a["available_at"] is not None and dt.datetime.fromisoformat(a["available_at"])>at:decision="NOT_YET_KNOWN_AT_OBSERVATION"
        elif a["available_at"] is None:decision="MATCHED_RESEARCH_ONLY_AVAILABILITY_UNKNOWN"
        elif a["status"]=="WAITING_FOR_TARGET":decision="MATCHED_PENDING_RESEARCH"
        else:decision="MATCHED_RESEARCH_ONLY"
        results.append(dict(asset=a["id"],decision=decision))
    return dict(venue=venue,instrument=instrument,observed_time=observed_time,dispositions=results,eligible_strategy_count=0,virtual_orders=0,real_orders=0)
def main():
    assets=stable_asset()
    for a in assets:check(a)
    kdb=ro(K/"observed-state-private.sqlite")
    facts=[json.loads(x[0]) for x in kdb.execute("select payload from observation_event where seq=0 order by observation")]
    kdb.close()
    bdb=ro(P/"current-btc-research-events-private.sqlite")
    bfacts=[json.loads(x[0]) for x in bdb.execute("select payload from event where seq=0")];bdb.close()
    bfacts.sort(key=lambda x:x["book_received"])
    assert len(bfacts)==2
    events=[(x["venue"],x["instrument"],x["received_utc"]) for x in facts]+[("BINANCE_USDM","BTCUSDT",x["book_received"]) for x in bfacts]
    decisions=[match(assets,*e) for e in events];assert len(decisions)==4
    # Real previous observations cannot see the later funding prospective asset.
    b=decisions[-2];assert any(x["asset"]=="RKA-BTCUSDT-FUNDING-PROSPECTIVE" and x["decision"]=="NOT_YET_KNOWN_AT_OBSERVATION" for x in b["dispositions"])
    assert any(x["asset"]=="RKA-BTCUSDT-FUNDING-PROSPECTIVE" and x["decision"]=="MATCHED_PENDING_RESEARCH" for x in decisions[-1]["dispositions"])
    assert all(sum(x["decision"]=="OUT_OF_SCOPE" for x in r["dispositions"])==2 for r in decisions)
    bad=assets[0]|{"qualified":True};reject=0
    try:match([bad],*events[-1])
    except ValueError:reject+=1
    else:raise AssertionError("qualification mutation accepted")
    db=sqlite3.connect(P/"research-asset-match-v3-private.sqlite")
    db.execute("create table if not exists record(kind text,id text,payload text,primary key(kind,id))")
    new=dup=0
    with db:
        items=[("asset",a["id"],canon(a)) for a in assets]+[("observation_disposition",sha(canon(d).encode()),canon(d)) for d in decisions]
        for k,i,p in items:
            old=db.execute("select payload from record where kind=? and id=?",(k,i)).fetchone()
            if old is None:db.execute("insert into record values(?,?,?)",(k,i,p));new+=1
            elif old==(p,):dup+=1
            else:raise ValueError("IMMUTABLE_CONFLICT")
    assert db.execute("select count(*) from record").fetchone()==(8,)
    db.close()
    print(json.dumps(dict(status="L1_REAL_RESEARCH_ASSET_SCOPE_MATCH_V3",research_assets=len(assets),actual_market_observations=len(events),scope_dispositions=sum(len(d["dispositions"]) for d in decisions),out_of_scope=sum(x["decision"]=="OUT_OF_SCOPE" for d in decisions for x in d["dispositions"]),not_yet_known=sum(x["decision"]=="NOT_YET_KNOWN_AT_OBSERVATION" for d in decisions for x in d["dispositions"]),availability_unknown=sum(x["decision"]=="MATCHED_RESEARCH_ONLY_AVAILABILITY_UNKNOWN" for d in decisions for x in d["dispositions"]),matched_pending_research=sum(x["decision"]=="MATCHED_PENDING_RESEARCH" for d in decisions for x in d["dispositions"]),qualified_strategies=0,virtual_orders=0,real_orders=0,qualification_mutation_rejected=reject,new=new,duplicates=dup,raw_rows_public=0,scope="Retrospective actual observation scope matching; unknown asset availability is explicit, not assumed known at historical observation; not authoritative registry/trusted time, no ESA or execution."),sort_keys=True,indent=2))
if __name__=="__main__":main()
