import json,pathlib,hashlib
from overlay import World,canon,digest
P=pathlib.Path(__file__).parent;raw=(P/"freeze.json").read_bytes()
assert hashlib.sha256(raw).hexdigest()=="4a7b721695b3db3ab1e687eb33bbd95f6a9627dc1187af8ccf376a64facfde66"
f=json.loads(raw);events=f["events"];event_hash=digest(events)
def run(policy,restart):
    w=World(policy);trace=[]
    for i,e in enumerate(events):
        trace.append(w.apply(e))
        if restart and i+1==f["checkpoint_after_event_count"]:
            state=json.loads(canon(w.s));w=World(policy,state)
    return {"trace":trace,"state":w.s}
all_results={}
for policy in f["policies"]:
    a=run(policy,False);b=run(policy,True);assert a==b
    actual=[x for x in a["trace"] if "fill" in x]
    assert [x["fill"] for x in actual]==f["expected_order_effects"][policy]
    assert [x["id"] for x in actual if x["status"]=="OBSERVATION_REFUSED"]==f["expected_refused_order_ids"]
    assert len([x for x in actual if x["status"]=="DUPLICATE_NO_EFFECT"])==1
    assert [x["status"] for x in a["trace"]].count("SOURCE_DUPLICATE_NO_EFFECT")==1
    assert [x["status"] for x in a["trace"]].count("SOURCE_GAP_HOLD")==1
    assert [x["status"] for x in a["trace"]].count("SOURCE_CONFLICT_HOLD")==1
    for x in actual:
        if "available" in x:assert x["fill"]<=x["available"]
    assert a["state"]["total_fill"]==sum(x["fill"] for x in actual)
    assert a["state"]["notional_cents"]==sum(x.get("notional_cents",0) for x in actual)
    all_results[policy]={"trace":a["trace"],"aggregate":{"total_fill":a["state"]["total_fill"],"notional_cents":a["state"]["notional_cents"],"hypothetical_fee_millicents":a["state"]["fee_millicents"],"state_digest":digest(a["state"])},"restart_exact":True}
assert event_hash==digest(events)
# Same event input run in interleaved worlds (rather than sequential) must give identical per-world outcomes.
worlds={p:World(p) for p in f["policies"]};traces={p:[] for p in worlds}
for e in events:
    for p,w in worlds.items():traces[p].append(w.apply(e))
assert all(traces[p]==all_results[p]["trace"] and digest(worlds[p].s)==all_results[p]["aggregate"]["state_digest"] for p in worlds)
print(json.dumps({"status":"PASS_SCOPED_SYNTHETIC_THREE_RECOVERY_SCENARIOS","source_event_digest":event_hash,"events":len(events),"worlds":all_results,"interleaved_worlds_match":True,"source_immutable":True,"real_orders":0,"actual_account_ledger":"NOT_RUN","native_engine_new_parity":"NOT_RUN","formal_m5_m10_B":"HOLD"},sort_keys=True,separators=(",",":")))
