import pathlib,hashlib,json,sys
from fractions import Fraction as F
P=pathlib.Path(__file__).parent
f=json.loads((P/"freeze.json").read_text())
result=json.loads((P/"result.json").read_text())
oldbytes=(P/"old-receipt.json").read_bytes();assert hashlib.sha256(oldbytes).hexdigest()==f["old_receipt_sha256"]
old=json.loads(oldbytes)["actual"]["main_cases"]
assert len(old)==32
new=result["new_rows"];assert len(new)==64 and result["new_engine_invocations"]==64
def audit(row):
    c=row["case"];a=row["actual"];s=c["side"];w=F(c["W"]);q=F(c["q"])
    assert row["status"]=="ENGINE_MATCH" and row["engine_invoked"] is True
    assert s in (-1,1) and q==(w/F(10000) if c["size_mode"]=="ratio" else F("0.350"))
    sizes=(F("0.1"),F("0.2")) if c["depth"]=="shallow" else (F(1),F(2))
    first=min(q,sizes[0]);second=min(q-first,sizes[1])
    legs=[(first,F(1000+s))]+([(second,F(1000+3*s))] if second else [])
    assert len(legs)==len(a["fills"])
    for (qty,price),fill in zip(legs,a["fills"]):
        assert (F(fill["qty"]),F(fill["price"]),F(fill["fee"]),fill["liquidity"])==(qty,price,qty*price/F(1000),"TAKER")
    n=sum(qty*price for qty,price in legs);fee=n/F(1000);filled=first+second
    total=filled+second*2+fee
    expected={"filled":filled,"remaining":q-filled,"wallet":w-fee,"position":s*filled,"notional":n,"fee":fee,"spread":filled,"depth_cost":second*2,"total_cost":total}
    assert all(F(a[k])==v for k,v in expected.items())
    assert a["terminal"]==("FILLED" if filled==q else "CANCELED") and a["cancel_count"]==int(filled<q)
    for k,expected_value in [("fill_rate",filled/q),("fill_notional_to_W",n/w),("total_cost_to_W",total/w)]:
        assert F(a[k]["numerator"],a[k]["denominator"])==expected_value
    assert F(row["required_upper_bound"])==F(1004)*q*F("1.001")<=w
    assert a["depth_callbacks"]==1 and row["denied_count"]==row["rejected_count"]==0
for row in old+new:audit(row)
assert {int(F(x["case"]["W"])) for x in new}==set(f["new_tiers"])
print(json.dumps({"status":"PASS_FRACTION_SECOND_ORACLE","new_native_rows":len(new),"historic_anchor_rows":len(old),"total_rows":len(old+new),"raw_market_data":False},sort_keys=True))
