"""Fixed artificial arrival-order recovery over existing UNKNOWN fixture.

Only two immutable synthetic observations, no general input, network or external
dispatch. Existing unknown_mock remains the sole ledger/state writer. Arrival
facts are append-only in the same isolated fixture DB; applied status is derived
from its original committed event rows, never another mutable acknowledgement.
"""
import argparse,hashlib,json,sqlite3,sys,types
from pathlib import Path
PINS={
 "mock/c_mock.py":"4ca5ce8fb8112dfebe53bd5b2f4da03e376c1dbb3ee54a68440fefa9c15c876e",
 "mock-unknown/unknown_mock.py":"d3b05d15094bb16a8b11b6966c1b677ce09bf3638c79aa8afc31b04d85fabc46",
}
SCOPE="STAGE_C_FIXED_SYNTHETIC_OBSERVATION_RECOVERY_ONLY"
class Hold(ValueError):pass
def need(ok,reason="OBSERVATION_RECONCILIATION_HOLD"):
    if not ok:raise Hold(reason)
def fixed_modules(root):
    root=Path(root).resolve();mods={}
    for rel,pin in PINS.items():
        path=root/rel
        need(path.resolve()==path and path.is_file(),"FIXED_SOURCE_PATH_REFUSED")
        b=path.read_bytes();need(hashlib.sha256(b).hexdigest()==pin,"FIXED_SOURCE_PIN_MISMATCH")
        # Only these two already fixed public fixture modules are allowed.
        m=types.ModuleType("fixed_"+path.stem);exec(compile(b,rel,"exec"),m.__dict__);mods[rel]=m
    return mods["mock/c_mock.py"],mods["mock-unknown/unknown_mock.py"]

def facts(unknown):
    return {label:(seq,event) for seq,(label,event) in enumerate(unknown.STEPS,1) if seq in (7,8)}

def init(path,base,unknown):
    # Build old known prefix only as setup; original fixture DB and source unmodified.
    unknown.init(path,base)
    for label,_ in unknown.STEPS[:6]:unknown.apply(path,base,label)
    with unknown.opened(path,"rw") as db:
        db.execute("BEGIN IMMEDIATE");s=unknown.audit(db,base);need(s["events"]==6 and s["unknown"] is True)
        db.execute("""CREATE TABLE observed_fixed_facts(arrival_seq INTEGER PRIMARY KEY, event_id TEXT UNIQUE NOT NULL,
                   body TEXT NOT NULL, body_sha TEXT NOT NULL)""")
        db.commit()
    return {"scope":SCOPE,"status":"FIXED_PREFIX_WITH_EMPTY_OBSERVATIONS","prefix_events":6,"external_dispatches":0,"real_orders":0,"real_funds":False}

def audit(db,base,unknown):
    state=unknown.audit(db,base)
    need(state["events"] in (6,7,8))
    need(db.execute("PRAGMA integrity_check").fetchone()==("ok",))
    need(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='observed_fixed_facts'").fetchone() is not None,"OBSERVATION_STORE_NOT_INITIALIZED")
    expected={e["id"]:(seq,e) for seq,e in facts(unknown).values()}
    rows=db.execute("SELECT arrival_seq,event_id,body,body_sha FROM observed_fixed_facts ORDER BY arrival_seq").fetchall()
    need(len(rows)<=2)
    observed={}
    for i,(seq,eid,body,h) in enumerate(rows,1):
        need(seq==i and eid in expected and eid not in observed)
        target,event=expected[eid]
        need(body==base.canonical(event) and h==base.sha(event))
        observed[eid]=(target,h)
    applied={}
    for seq,eid,body,h in db.execute("SELECT seq,event_id,body,body_sha FROM events WHERE seq>=7 ORDER BY seq"):
        need(eid in observed and observed[eid]==(seq,h),"APPLIED_FACT_WITHOUT_OBSERVATION_HOLD")
        need(body==base.canonical(expected[eid][1]))
        applied[eid]=h
    info=[]
    for arrival,eid,_,h in rows:
        target=observed[eid][0]
        disposition="APPLIED_FROM_ORIGINAL_COMMIT" if eid in applied else (
                    "OBSERVED_READY" if target==state["events"]+1 else "OBSERVED_WAITING_PREDECESSOR")
        info.append({"arrival_seq":arrival,"event_id":eid,"fixed_application_seq":target,"body_sha":h,"disposition":disposition})
    ready=[v for v in info if v["disposition"]=="OBSERVED_READY"];need(len(ready)<=1)
    return {"scope":SCOPE,"status":"HOLD_UNRESOLVED_MOCK" if state["unknown"] else "RECONCILED_FIXED_MOCK_ONLY",
      "observation_order":"LOGICAL_LOCAL_ARRIVAL_SEQUENCE_ONLY","observed_count":len(info),"applied_count":len(applied),
      "observations":info,"next_ready":ready[0]["event_id"] if ready else None,"original_state":state,
      "external_dispatches":0,"real_orders":0,"real_funds":False}

def report(path,base,unknown):
    with unknown.opened(path,"ro") as db:
        db.execute("BEGIN");result=audit(db,base,unknown);db.commit();return result

def observe(path,base,unknown,label,fault="none"):
    labels=facts(unknown)
    if label=="conflict-cancel":
        seq,event=labels["confirmed-cancel-remainder"];event={**event,"quantity":2}
    else:
        need(label in labels,"FIXED_OBSERVATION_LABEL_REQUIRED");seq,event=labels[label]
    need(fault in ("none","precommit","postcommit"),"FIXED_FAULT_REQUIRED")
    with unknown.opened(path,"rw") as db:
        db.execute("BEGIN IMMEDIATE");prior=audit(db,base,unknown)
        old=db.execute("SELECT body_sha FROM observed_fixed_facts WHERE event_id=?",(event["id"],)).fetchone()
        h=base.sha(event)
        if old:
            need(old==(h,),"OBSERVATION_ID_CONFLICT")
            db.commit();return {"scope":SCOPE,"status":"OBSERVATION_REPLAY_NO_EFFECT","event_id":event["id"],"real_orders":0}
        need(label in labels and event==labels[label][1],"FIXED_OBSERVATION_IDENTITY_REFUSED")
        db.execute("INSERT INTO observed_fixed_facts VALUES(?,?,?,?)",(prior["observed_count"]+1,event["id"],base.canonical(event),h))
        audit(db,base,unknown)
        if fault=="precommit":
            import os;os._exit(82)
        db.commit()
        if fault=="postcommit":
            import os;os._exit(81)
        return {"scope":SCOPE,"status":"OBSERVATION_RECORDED_NO_LEDGER_EFFECT","event_id":event["id"],"real_orders":0}

def drain_one(path,base,unknown,fault="none"):
    # No second application state. After a lost acknowledgement, original event
    # row + body hash constitutes the only committed-effect evidence.
    need(fault in ("none","precommit","postcommit"),"FIXED_FAULT_REQUIRED")
    view=report(path,base,unknown);ready=view["next_ready"]
    if ready is None:return {"scope":SCOPE,"status":"NO_READY_OBSERVATION_NO_EFFECT","real_orders":0}
    label=next(label for label,(_,e) in facts(unknown).items() if e["id"]==ready)
    result=unknown.apply(path,base,label,fault)
    after=report(path,base,unknown)
    need(any(row["event_id"]==ready and row["disposition"]=="APPLIED_FROM_ORIGINAL_COMMIT" for row in after["observations"]))
    return {"scope":SCOPE,"status":"ORIGINAL_MOCK_APPLIED_OR_REPLAYED","event_id":ready,
            "original_receipt":result,"real_orders":0}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--archive-root",required=True,type=Path)
    q=p.add_subparsers(dest="action",required=True)
    for label in ("init","report"):q.add_parser(label).add_argument("db",type=Path)
    o=q.add_parser("observe");o.add_argument("db",type=Path);o.add_argument("label",choices=("confirmed-late-partial","confirmed-cancel-remainder","conflict-cancel"))
    o.add_argument("--fixture-fault",choices=("none","precommit","postcommit"),default="none")
    d=q.add_parser("drain-one");d.add_argument("db",type=Path);d.add_argument("--fixture-fault",choices=("none","precommit","postcommit"),default="none")
    a=p.parse_args(argv)
    try:
        b,u=fixed_modules(a.archive_root)
        if a.action=="init":out=init(a.db,b,u)
        elif a.action=="report":out=report(a.db,b,u)
        elif a.action=="observe":out=observe(a.db,b,u,a.label,a.fixture_fault)
        else:out=drain_one(a.db,b,u,a.fixture_fault)
    except (Hold,ValueError,TypeError,OSError,sqlite3.Error) as exc:
        reason=str(exc);print(json.dumps({"status":"HOLD_NO_NEW_EFFECT","reason":reason if reason.isupper() and len(reason)<=100 else "FIXTURE_UNKNOWN","real_orders":0}),file=sys.stderr)
        return 2
    print(json.dumps(out,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
