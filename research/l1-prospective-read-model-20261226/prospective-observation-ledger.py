"""Read-only, precommit-bound observation records for two actual scientific forecast tasks.
Pending never equals a zero observation or score. No future retrieval, strategy activation, orders.
"""
import hashlib,json,datetime as dt,sqlite3
from pathlib import Path
P=Path(__file__).resolve().parent;K=P.parent/"df-fr-kraken-hourly-private"
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
specs=[
    dict(id="BTC_USDM_FUNDING_20261226_1600",scope="BINANCE_USDM_BTCUSDT",forecast=P/"funding-20261226-1600-private-forecast.json",pin="c520b0d979861761fcb34cfa2ba6d8de74f676898100dea40e56d388a27d0104",outcome=P/"funding-20261226-1600-private-outcome.json",target="2026-12-26T16:00:00+00:00",target_end="2026-12-26T16:05:00+00:00",kind="funding"),
    dict(id="KRAKEN_XBT_VARIANCE_20261227",scope="KRAKEN_XBTUSD",forecast=K/"prospective-variance-20261227-private.json",pin="60dff69b00d84fa540d774b89b9b5b69bbd8ce88f432904d77c6efe09a87b1fe",outcome=K/"prospective-variance-20261227-outcome-private.json",target="2026-12-27T00:00:00+00:00",target_end="2026-12-28T00:00:00+00:00",kind="variance")]
def status(s,now):
    raw=s["forecast"].read_bytes()
    if sha(raw)!=s["pin"]:raise ValueError("PRECOMMIT_PIN")
    f=json.loads(raw)
    frozen=dt.datetime.fromisoformat(f["frozen_at_utc"]);target=dt.datetime.fromisoformat(s["target"]);end=dt.datetime.fromisoformat(s["target_end"])
    assert frozen<target<end and now>=frozen
    actual=None;outsha=None
    if s["outcome"].exists():
        if now<end:raise ValueError("OUTCOME_BEFORE_TARGET_COMPLETE")
        out=s["outcome"].read_bytes();actual=json.loads(out);outsha=sha(out)
        if actual.get("forecast_sha256")!=s["pin"]:raise ValueError("OUTCOME_WRONG_FORECAST")
        state="SCORED_OBSERVATION_RESEARCH_ONLY"
    else:state="PENDING_TARGET" if now<end else "TARGET_ELAPSED_AWAITING_SOURCE_OR_SCORER"
    return dict(id=s["id"],scope=s["scope"],target=s["target"],target_end=s["target_end"],forecast_sha256=s["pin"],state=state,outcome_sha256=outsha,actual_result_available=actual is not None,eligible_strategy=False,real_orders=0)
def main():
    now=dt.datetime.now(dt.timezone.utc);obs=[status(s,now) for s in specs]
    controls=0
    try:status(specs[0]|{"pin":"0"*64},now)
    except ValueError:controls+=1
    else:raise AssertionError("tampered forecast accepted")
    # Immutable observation records keyed by content, separate from business states.
    db=sqlite3.connect(P/"prospective-observation-read-model-private.sqlite")
    db.execute("create table if not exists state (id text,payload_hash text,payload text,primary key(id,payload_hash))")
    new=dup=0
    with db:
        for x in obs:
            p=canon(x);h=sha(p.encode());old=db.execute("select payload from state where id=? and payload_hash=?",(x["id"],h)).fetchone()
            if old is None:db.execute("insert into state values(?,?,?)",(x["id"],h,p));new+=1
            elif old==(p,):dup+=1
            else:raise ValueError("STATE_CONFLICT")
    assert db.execute("pragma integrity_check").fetchone()==("ok",);db.close()
    print(json.dumps(dict(status="L1_PROSPECTIVE_OBSERVATION_READ_MODEL",records=len(obs),states={x["id"]:x["state"] for x in obs},actual_scores_available=sum(x["actual_result_available"] for x in obs),source_pin_rejections=controls,new=new,duplicates=dup,real_orders=0,raw_rows_public=0,scope="Private committed forecast/outcome binding, read-only observation status. A pending or not-obtained event is never assigned zero error. No strategy eligibility."),indent=2,sort_keys=True))
if __name__=="__main__":main()
