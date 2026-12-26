import sys,json,pathlib,hashlib,decimal
p=pathlib.Path(sys.argv[1]);raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()=="49b0986f87650e3cac8e37a353565cc5094a7c396347a1809294bffd18b1f7e1"
data=json.loads(raw);times=[e["header"]["received_time"] for e in data]
assert len(times)==4855 and all(a<=b for a,b in zip(times,times[1:]))
# Use linear strict filtering, not bisect; independent per-boundary reconstruction.
minute=60*10**9
cuts=[b for b in range((times[0]//minute+1)*minute,times[-1]+1,minute)]
assert len(cuts)==2
res=json.loads(pathlib.Path(sys.argv[2]).read_text()); digests=json.loads(pathlib.Path(sys.argv[3]).read_text())
assert res["status"]=="PASS_SCOPED_STRICT_OBSERVED_MINUTE_PARITY" and len(digests)==len(cuts)==2
D=decimal.Decimal
for i,t in enumerate(cuts):
    selected=[e for e in data if e["header"]["received_time"]<t]
    assert len(selected)==res["boundary_results"][i]["included_groups"]
    assert len(data)-len(selected)==res["boundary_results"][i]["excluded_future_groups"]
    states={}
    for event in selected:
        if event["header"]["event_type"]=="snapshot":states.clear()
        for s,p,q in event["levels"]:
            k=(s,D(p));v=D(q)
            if v==0:states.pop(k,None)
            else:states[k]=v
    assert len(states)==res["boundary_results"][i]["visible_level_count"]
    # Native data is checked exactly against its own Decimal oracle at each boundary.
    # Separate pass independently verifies numerical state reconstruction via private fingerprint.
    canonical=sorted((side,str(k),str(v)) for (side,k),v in states.items())
    digest=hashlib.sha256(json.dumps(canonical,separators=(",",":")).encode()).hexdigest()
    assert digest==digests[i],"PRIVATE_STATE_FINGERPRINT_MISMATCH"
assert res["real_orders"]==res["market_requests_in_replay"]==0
print(json.dumps({"status":"PASS_SECOND_STRICT_TIME_STATE_RECONSTRUCTION","boundaries":len(cuts),"private_fingerprint_match":True,"raw_exported":False},sort_keys=True))
