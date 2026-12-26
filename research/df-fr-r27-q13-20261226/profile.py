import csv,datetime as dt,pathlib,hashlib,json,sys,collections
from decimal import Decimal
root=pathlib.Path(sys.argv[1]);receipt=json.loads(pathlib.Path(sys.argv[2]).read_text())
assert receipt["commit"]=="daffce81c119edda24ca19906467598bf972fc61"
expected=["symbol","datetime_utc","funding_rate","mark_price","open_interest","open_interest_value"]
profiles=[];timesets=[]
def ts(v):
    x=dt.datetime.fromisoformat(v.replace("Z","+00:00"))
    # The publisher explicitly labels this field UTC.
    if x.tzinfo is None:x=x.replace(tzinfo=dt.timezone.utc)
    if x.utcoffset()!=dt.timedelta(0):raise ValueError("NOT_UTC")
    return x
for item in receipt["objects"][1:]:
    p=root/item["name"];assert p.stat().st_size==item["bytes"]
    with p.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==item["sha256"]
    with p.open(newline="",encoding="utf-8-sig") as f:
        reader=csv.DictReader(f)
        assert reader.fieldnames==expected, "CSV_HEADER"
        rows=list(reader)
    symbol=item["name"].split("_")[0];assert len(rows)<=100000 and len(rows)>0
    gaps=collections.Counter();nulls=collections.Counter();signs=collections.Counter();times=[];prev=None
    for r in rows:
        assert r["symbol"]==symbol and None not in r and all(v is not None for v in r.values())
        t=ts(r["datetime_utc"]);times.append(t)
        if prev is not None:gaps[int((t-prev).total_seconds())]+=1
        prev=t
        for name in expected[2:]:
            val=r[name]
            if not val.strip():nulls[name]+=1;continue
            d=Decimal(val)
            assert d.is_finite()
            if name=="mark_price":assert d>0
            if name.startswith("open_interest"):assert d>=0
            if name=="funding_rate":signs["positive" if d>0 else "negative" if d<0 else "zero"]+=1
    assert len(times)==len(rows);tsset=set(times);timesets.append(tsset)
    target=dt.datetime(2026,12,5,0,tzinfo=dt.timezone.utc)
    profiles.append({"symbol":symbol,"rows":len(rows),"first_utc":min(times).isoformat(),"last_utc":max(times).isoformat(),"unique_timestamps":len(tsset),"duplicate_timestamps":len(times)-len(tsset),"nonincreasing_pairs":sum(v for k,v in gaps.items() if k<=0),"gap_histogram_seconds":dict(sorted(gaps.items())),"null_counts":dict(nulls),"funding_sign_counts":dict(signs),"q11_next_funding_timestamp_present":target in tsset,"source_claim":"APPLIED_RATE_AND_MARK_AT_FUNDING_TIME","historical_availability":"UNKNOWN","official_exchange_authentication":"UNKNOWN","strategy_eligible":False})
print(json.dumps({"status":"SCOPED_SETTLED_RATE_CANDIDATE_PHYSICAL_PROFILE","profiles":profiles,"shared_timestamps":len(set.intersection(*timesets)),"real_settlement_receipts":0,"formal_m4":"HOLD","raw_values_exported":False},sort_keys=True,indent=2))
