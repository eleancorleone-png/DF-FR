"""Retain original monthly gap; separately bind the checksum-verified official daily correction."""
import csv,io,json,sqlite3,hashlib,zipfile,datetime as dt,importlib.util
from pathlib import Path
from decimal import Decimal as D
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("reference",P/"reconcile-btc-risk-year.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
manifest=json.loads((P/"btc-risk-year-private-manifest.json").read_text())
db=sqlite3.connect(P/"btc-year-mark-private.sqlite")
db.execute("create table if not exists mark(ts_ms integer primary key,open text,high text,low text,close text,source_kind text,source_sha256 text)")
data={}
for x in manifest:
    if x["kind"]!="markPriceKlines" or not x["status"].startswith("VERIFIED"):continue
    for r in m.rows(x):
        t=int(r["open_time"]);assert t not in data
        data[t]=(t,r["open"],r["high"],r["low"],r["close"],"MONTHLY",x["sha256"])
start=int(dt.datetime(2025,12,1,tzinfo=dt.timezone.utc).timestamp())*1000
end=int(dt.datetime(2026,12,1,tzinfo=dt.timezone.utc).timestamp())*1000
expected=set(range(start,end,3600000))
missing=expected-set(data);assert len(missing)==24 and len(data)==8736
receipt=json.loads((P/"daily-gap-receipt.json").read_text());assert receipt["status"]=="DAILY_SOURCE_EXACT_COVERAGE"
raw=(P/"daily-gap-BTCUSDT-1h-2026-06-29.zip").read_bytes();assert hashlib.sha256(raw).hexdigest()==receipt["sha256"]
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    rows=list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]))))
assert {int(r["open_time"]) for r in rows}==missing and len(rows)==24
for r in rows:
    t=int(r["open_time"]);o,h,l,c=[D(r[k]) for k in ("open","high","low","close")]
    assert 0<l<=min(o,c)<=max(o,c)<=h and int(r["close_time"])==t+3599999
    assert t not in data
    data[t]=(t,r["open"],r["high"],r["low"],r["close"],"DAILY",receipt["sha256"])
assert set(data)==expected
adds=dup=0
with db:
    for t,v in sorted(data.items()):
        old=db.execute("select * from mark where ts_ms=?",(t,)).fetchone()
        if old is None:db.execute("insert into mark values(?,?,?,?,?,?,?)",v);adds+=1
        elif old==v:dup+=1
        else:raise ValueError("MARK_PROVENANCE_CONFLICT")
assert db.execute("pragma integrity_check").fetchone()==("ok",)
counts=dict(db.execute("select source_kind,count(*) from mark group by source_kind"))
assert counts=={"MONTHLY":8736,"DAILY":24}
db.close()
out=[]
for x in json.loads((P/"btc-associated-year-private-manifest.json").read_text()):
    raw=(P/f'btc-associated-half-{x["half"]}.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==x["sha256"]
    for r in json.loads(raw):
        t=int(r["fundingTime"]);p=D(r["markPrice"]);h=t//3600000*3600000
        q=data[h];lo,hi=D(q[3]),D(q[2])
        prior=data.get(h-3600000)
        out.append((p!=D(q[1]),not lo<=p<=hi, bool(prior and D(prior[3])<=p<=D(prior[2])),t-h))
print(json.dumps(dict(status="L1_YEAR_MARK_SOURCE_GAP_RECONCILED",original_monthly_rows=counts["MONTHLY"],separate_daily_rows=counts["DAILY"],merged_mark_hours=len(data),missing_hours=0,new=adds,duplicates=dup,associated_funding_events=len(out),hour_open_differs=sum(x[0] for x in out),outside_current_hour_range=sum(x[1] for x in out),outside_but_in_prior_range=sum(x[1] and x[2] for x in out),unaligned_events=sum(x[3]!=0 for x in out),maximum_offset_ms=max(x[3] for x in out),real_orders=0,raw_rows_public=0,scope="Monthly and daily verified originals retain separate row provenance; hourly mark discrepancy is not corrected by guessing settlement prices; official associated price remains funding reference. Binance Vision CC BY-NC-SA 4.0."),indent=2,sort_keys=True))
