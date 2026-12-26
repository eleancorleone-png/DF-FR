"""Independent audit against precommitted vectors and integer invariants."""
import json,pathlib,hashlib
P=pathlib.Path(__file__).parent;f=json.loads((P/"freeze.json").read_text());r=json.loads((P/"result.json").read_text())
assert hashlib.sha256((P/"freeze.json").read_bytes()).hexdigest()=="4a7b721695b3db3ab1e687eb33bbd95f6a9627dc1187af8ccf376a64facfde66"
assert r["source_event_digest"]==hashlib.sha256(json.dumps(f["events"],sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
expected_totals={"PERSIST":47,"RESET_ON_SIZE_CHANGE":57,"HALF_RECOVERY_ON_SIZE_CHANGE":54}
checks=0
for policy,world in r["worlds"].items():
 trace=world["trace"];assert len(trace)==len(f["events"])==28 and world["restart_exact"]
 quantities=[];notional=fee=0;seen=set()
 for e,x in zip(f["events"],trace):
  if e["type"]!="order":continue
  quantities.append(x["fill"]);assert x["id"]==e["id"]
  if e["id"] in seen:
   assert x["status"]=="DUPLICATE_NO_EFFECT" and x["fill"]==0
   continue
  seen.add(e["id"])
  if x["status"]=="OBSERVATION_REFUSED":
   assert x["fill"]==0;continue
  price=1001 if e["side"]=="BUY" else 999
  avail=max(0,x["display"]-x["before_consumed"]);q=min(e["qty"],avail)
  assert q==x["fill"] and x["available"]==avail and q+x["remaining"]==e["qty"]
  assert q*price==x["notional_cents"]==x["fee_millicents"]
  notional+=q*price;fee+=q*price;checks+=1
 assert quantities==f["expected_order_effects"][policy]
 assert sum(quantities)==expected_totals[policy]==world["aggregate"]["total_fill"]
 assert notional==world["aggregate"]["notional_cents"] and fee==world["aggregate"]["hypothetical_fee_millicents"]
assert r["real_orders"]==0 and r["native_engine_new_parity"]=="NOT_RUN" and r["actual_account_ledger"]=="NOT_RUN"
print(json.dumps({"status":"PASS_SEPARATE_FROZEN_VECTOR_AND_INTEGER_AUDIT","three_worlds":3,"order_effect_rows":51,"classified_available_checks":checks,"source_events":28,"raw_real_data":False},sort_keys=True))
