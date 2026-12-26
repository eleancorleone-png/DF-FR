import json,pathlib,hashlib
from fractions import Fraction as F
P=pathlib.Path(__file__).parent;raw=(P/"freeze.json").read_bytes();f=json.loads(raw)
assert hashlib.sha256(raw).hexdigest()=="ce9a5b5b786d069ec1c0426e96859081e82e43f0084855c142e2d64bf4436ad4"
r=json.loads((P/"native.json").read_text());arms=[]
for arm in r["arms"]:
    assert arm["callback_count"]==len(arm["rows"])==7 and arm["open_orders"]==arm["rejects"]==arm["denied"]==0
    expected_prices=F(f["ask"] if arm["side"]==1 else f["bid"])
    qtys=[];fee=F(0);notional=F(0);cancels=0
    consumed=F(0)
    for i,row in enumerate(arm["rows"]):
        q=F(row["filled"]);request=F(row["requested"])
        assert request==F(f["quantity"]) and 0<=q<=min(request,F(row["target_size"]))
        assert F(row["leaves"])==request-q
        assert row["status"]==("FILLED" if q==request else "CANCELED")
        cancels+=q<request
        assert sum((F(x["qty"]) for x in row["fills"]),F(0))==q
        for z in row["fills"]:
            assert F(z["price"])==expected_prices and z["liquidity"]=="TAKER"
            assert F(z["fee"])==F(z["qty"])*expected_prices*F(f["fee"])
            fee+=F(z["fee"]);notional+=F(z["qty"])*expected_prices
        qtys.append(q)
    assert cancels==arm["cancels"] and F(arm["wallet"])==F(f["wallet"])-fee
    assert F(arm["position"])==arm["side"]*sum(qtys) and notional<F(f["wallet"])
    matches=[name for name,p in f["predictions"].items() if list(map(F,p))==qtys]
    assert matches==["retained_consumption_over_empty_readd"]
    arms.append({"side":arm["side"],"matches_frozen_prediction":matches[0],"orders":7,"positive_fills":sum(q>0 for q in qtys),"total_qty":str(sum(qtys)),"readd_second_order_zero":qtys[-1]==0,"wallet_exact":True})
assert len(arms)==2 and r["real_orders"]==0
print(json.dumps({"status":"PASS_SCOPED_NATIVE_OBSERVATION_WITH_RESET_COUNTEREXAMPLE","arms":arms,"actual_new_native_orders":14,"independent_exact_ledger_rows":14,"native_readd_reset_prediction":"FALSIFIED_FOR_EMPTY_SIDE_SNAPSHOT","true_delete_delta_semantics":"NOT_RUN","formal_market_capacity":"HOLD"},sort_keys=True,indent=2))
