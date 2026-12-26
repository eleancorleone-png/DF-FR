import json,pathlib,hashlib
from fractions import Fraction as F
P=pathlib.Path(__file__).parent
raw=(P/"freeze.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="219c2dba512df5a1a1567258b32ff91a98694ed149309f3c0e4b55301cb9109b"
f=json.loads(raw);r=json.loads((P/"result.json").read_text())
assert r["native_engine_invocations"]==2 and r["formal_active_esa"]==r["real_orders"]==0
checked=0
for case,row in zip(f["cases"],r["cases"]):
    assert case["id"]==row["case"] and case["expected"]==row["classification"] and not row["active_eligible"]
    if case["expected"]!="VIRTUAL_TEST_ONLY":
        assert not row["native_invoked"] and row["orders"]==0 and "engine" not in row;continue
    assert row["native_invoked"] and row["orders"]==1
    a=row["engine"]["actual"];w=F(case["wallet"]);q=w/F(10000)
    first=min(q,F("0.1"));second=min(q-first,F("0.2"));filled=first+second
    n=first*1001+second*1003;fee=n/F(1000)
    assert F(a["filled"])==filled and F(a["remaining"])==q-filled
    assert F(a["position"])==filled and F(a["wallet"])==w-fee
    assert F(a["notional"])==n and F(a["fee"])==fee
    assert a["terminal"]==("FILLED" if q==filled else "CANCELED")
    assert len(a["fills"])==(1+int(second>0))
    assert sum((F(x["qty"])*F(x["price"]) for x in a["fills"]),F(0))==n
    assert sum((F(x["fee"]) for x in a["fills"]),F(0))==fee
    checked+=1
assert checked==2 and len(r["cases"])==6 and set(r["expected_negative_controls"])=={"wallet_tamper","wrong_candidate","wrong_context","activate_refused"}
print(json.dumps({"status":"PASS_SEPARATE_FRACTION_ENGINE_AUDIT","native_ledger_rows":checked,"cash_or_unknown_no_order":4,"negative_controls":4,"active_strategies":0,"real_orders":0},sort_keys=True))
