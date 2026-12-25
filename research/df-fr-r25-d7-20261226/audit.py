# Independent standard-library recomputation; no import of candidate or engine.
import pathlib, json, hashlib, decimal
p=pathlib.Path(__file__).resolve().parent
raw=(p/"fixture.json").read_bytes()
out=(p/"result1.json").read_bytes()
assert out==(p/"result2.json").read_bytes()
x=json.loads(raw);y=json.loads(out)
assert y["raw_sha256"]==hashlib.sha256(raw).hexdigest()
assert y["real_requests"]==y["real_orders"]==0
D=decimal.Decimal
state={"bids":{},"asks":{}}
assert len(y["rows"])==1+len(x["updates"])==3
for j,(original,row) in enumerate(zip([x["snapshot"]]+x["updates"],y["rows"],strict=True)):
    for side in state:
        for price,size in original[side]:
            k,v=D(price),D(size)
            if v:state[side][k]=v
            else:state[side].pop(k,None)
        assert dict((D(a),D(b)) for a,b in row[side])==state[side]
    assert row["identity"]=={k:original[k] for k in ("lastUpdateId","U","u","pu") if k in original}
    assert row["event_ns"]==original["event_ms"]*1000000
    assert row["observed_ns"]==original["observed_ms"]*1000000
    assert row["sequence"]==original.get("u",original.get("lastUpdateId"))
    assert row["flags"][-1]&128 and not any(f&128 for f in row["flags"][:-1])
    assert row["historical_available"] is None and row["strategy_eligible"] is False
assert len(set(y["rejections"]))==14
print(json.dumps({"status":"PASS_INDEPENDENT_DETERMINISTIC_RECEIPT_ORACLE","events":3,"negative_labels":14,"sha256":hashlib.sha256(out).hexdigest(),"scope":"literal synthetic output audit; no independent native rerun"},sort_keys=True))
