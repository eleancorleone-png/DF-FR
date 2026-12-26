"""Read-only market observation -> descriptive state -> research-only disposition.
No live or virtual order interface; no account access. Never treats rejection as execution.
"""
import argparse,datetime as dt,hashlib,json,math,sqlite3
from pathlib import Path
P=Path(__file__).resolve().parent
SRC="https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=60"
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def digest(b):return hashlib.sha256(b).hexdigest()
def load_observation(raw,meta,asset):
    if meta["source"]!=SRC or meta.get("sha256")!=digest(raw):raise ValueError("SOURCE_BINDING")
    if asset["schema"]!="DF_FR_RESEARCH_ASSET_L1" or asset["venue"]!="KRAKEN_SPOT" or asset["instrument"]!="XBTUSD" or asset["decision_period_seconds"]!=3600:raise ValueError("ASSET_SCOPE")
    if asset.get("esa_qualified") is not False or asset.get("status")!="RESEARCH_ONLY" or asset.get("state_thresholds")!=[.75,1.25]:raise ValueError("UNQUALIFIED_ASSET_MUTATION")
    j=json.loads(raw)
    if j.get("error")!=[]:raise ValueError("SOURCE_ERROR")
    allrows=j["result"]["XXBTZUSD"]
    if len(allrows)<193 or any(b[0]-a[0]!=3600 for a,b in zip(allrows,allrows[1:])):raise ValueError("GAP_OR_INSUFFICIENT")
    rows=allrows[:-1]
    recv=dt.datetime.fromisoformat(meta["received_utc"].replace("Z","+00:00")).timestamp()
    last=rows[-1][0]+3600
    if not 0<=recv-last<7200:raise ValueError("STALE_OR_FUTURE")
    recent=rows[-192:]
    nums=[]
    for row in recent:
        o,h,l,c=map(float,row[1:5])
        if not all(math.isfinite(x) and x>0 for x in (o,h,l,c)) or not l<=min(o,c)<=max(o,c)<=h:raise ValueError("BAD_OHLC")
        nums.append(math.log(c/o)**2)
    x=math.fsum(nums[-24:]);base=math.fsum(nums[:-24])/7
    if base<=0:raise ValueError("ZERO_BASELINE")
    ratio=x/base;state="LOWER_PROXY" if ratio<.75 else "HIGHER_PROXY" if ratio>1.25 else "MIDDLE_PROXY"
    key=digest(canon([meta["sha256"],meta["received_utc"],asset["id"]]).encode())
    facts=dict(event_type="OBSERVED_MARKET_FACT",key=key,venue=asset["venue"],instrument=asset["instrument"],raw_sha256=meta["sha256"],received_utc=meta["received_utc"],last_completed_end_utc=dt.datetime.fromtimestamp(last,dt.timezone.utc).isoformat(),rows=len(rows),discarded_open_rows=1)
    inf=dict(event_type="DESCRIPTIVE_INFERENCE",key=key,asset_id=asset["id"],variance_ratio=ratio,state=state,definition=asset["state_definition"],confidence="UNVALIDATED")
    disp=dict(event_type="VIRTUAL_RESEARCH_DISPOSITION",key=key,decision="REJECT_NO_QUALIFIED_ESA",reason="research asset is not an eligible strategy",virtual_orders=0,virtual_fills=0,real_orders=0,ledger_changes=0)
    return (facts,inf,disp),rows
def persist(path,events):
    db=sqlite3.connect(path)
    db.execute("create table if not exists observation_event (observation text,seq integer,payload text, primary key(observation,seq))")
    new=0;repeat=0
    with db:
        for i,event in enumerate(events):
            row=(event["key"],i,canon(event))
            prev=db.execute("select payload from observation_event where observation=? and seq=?",row[:2]).fetchone()
            if prev is None:db.execute("insert into observation_event values (?,?,?)",row);new+=1
            else:
                if prev!=(row[2],):raise ValueError("EVENT_CONFLICT")
                repeat+=1
    assert db.execute("pragma integrity_check").fetchone()==("ok",)
    total=db.execute("select count(*) from observation_event").fetchone()[0];db.close()
    return new,repeat,total
def main():
    asset_raw=(P/"observation-research-asset.json").read_bytes();asset=json.loads(asset_raw)
    paths=[(P/"ohlc.json",P/"acquisition.json"),(P/"live-observation-20261226-0617.json",P/"live-observation-20261226-0617-receipt.json")]
    observations=[];raws=[];metas=[];rowsets=[]
    for f,r in paths:
        raw=f.read_bytes();meta=json.loads(r.read_bytes())
        events,rows=load_observation(raw,meta,asset);observations.append(events);rowsets.append(rows);raws.append(raw);metas.append(meta)
    a,b=[{r[0]:r for r in rows} for rows in rowsets]
    overlap=a.keys()&b.keys();changed=sum(a[k]!=b[k] for k in overlap);advanced=len(b.keys()-a.keys())
    assert advanced>0
    # Reject changed identity and stale data without touching persistent outcome.
    rejects=0
    for patch_asset,patch_meta in [({"esa_qualified":True},{}),({"venue":"OTHER"},{}),({},{"sha256":"0"*64}),({},{"received_utc":"2030-01-01T00:00:00Z"})]:
        try:load_observation(raws[1],metas[1]|patch_meta,asset|patch_asset)
        except ValueError:rejects+=1
        else:raise AssertionError("bad input accepted")
    events=[e for trio in observations for e in trio]
    # Persist per-observation transaction, then reopen and replay.
    path=P/"observed-state-private.sqlite"
    n=r=0
    for trio in observations:
        a1,b1,total=persist(path,trio);n+=a1;r+=b1
    n2=r2=0
    for trio in observations:
        a1,b1,total=persist(path,trio);n2+=a1;r2+=b1
    assert total==6 and n2==0 and r2==6
    assert all(t[2]["decision"]=="REJECT_NO_QUALIFIED_ESA" for t in observations)
    print(json.dumps(dict(status="L1_ACTUAL_PUBLIC_OBSERVATION_RESEARCH_DISPOSITION",observations=len(observations),previous_and_latest_source_sha256=[m["sha256"] for m in metas],advanced_completed_hours=advanced,overlapping_completed_hours=len(overlap),changed_overlap_rows=changed,asset_sha256=digest(asset_raw),persisted_events=total,new=n,repeated_initial=r,reopen_new=n2,reopen_duplicates=r2,negative_controls=rejects,real_orders=0,virtual_orders=0,virtual_fills=0,ledger_changes=0,disposition="REJECT_NO_QUALIFIED_ESA",scope="Two actually received public hourly vintages; qualitative proxy state only, no active strategy or fill, not continuous shadow or full Stage A."),sort_keys=True,indent=2))
if __name__=="__main__":main()
