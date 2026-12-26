"""Full-year funding/official associated mark reconciliation and virtual constant-quantity oracle.
No actual positions, exchange orders, risk settings, or trading decisions.
"""
import json,hashlib,csv,zipfile,io,sqlite3
from pathlib import Path
from decimal import Decimal as D,localcontext
from fractions import Fraction as F
P=Path(__file__).resolve().parent
def rows(x):
    k=x["kind"];m=x["month"]
    if m=="2026-11":f=P.parent/"df-fr-binance-official-private"/("um-BTC-mark-1h-Nov.zip" if k=="markPriceKlines" else "um-BTC-funding-Nov.zip")
    else:f=P/(k+f"-BTCUSDT-1h-{m}.zip" if k=="markPriceKlines" else k+f"-BTCUSDT-fundingRate-{m}.zip")
    raw=f.read_bytes();assert hashlib.sha256(raw).hexdigest()==x["sha256"]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:return list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]))))
def run(path):
    manifest=json.loads((P/"btc-risk-year-private-manifest.json").read_text());rate={};mark={}
    for x in manifest:
        if not x["status"].startswith("VERIFIED"):continue
        for r in rows(x):
            if x["kind"]=="fundingRate":
                t=int(r["calc_time"]);assert t not in rate;rate[t]=D(r["last_funding_rate"])
            else:
                t=int(r["open_time"]);assert t not in mark
                mark[t]=tuple(D(r[k]) for k in ("open","low","high"))
    official={}
    for x in json.loads((P/"btc-associated-year-private-manifest.json").read_text()):
        if x["status"]!="VERIFIED_RESPONSE":continue
        raw=(P/f'btc-associated-half-{x["half"]}.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==x["sha256"]
        for r in json.loads(raw):
            t=int(r["fundingTime"]);assert t not in official
            official[t]=(D(r["fundingRate"]),D(r["markPrice"]))
    common=set(rate)&set(official);matching={t for t in common if rate[t]==official[t][0]}
    hourly=sum((t//3600000)*3600000 in mark for t in matching)
    diff=outside=not_aligned=0
    for t in matching:
        h=t//3600000*3600000
        if t!=h:not_aligned+=1
        if h in mark:
            p=official[t][1];o,lo,hi=mark[h];diff+=int(p!=o);outside+=int(not lo<=p<=hi)
    db=sqlite3.connect(path);db.execute("pragma synchronous=FULL")
    db.execute("create table if not exists settlement(ts_ms integer,qty text,flow text,rate text,associated_mark text,primary key(ts_ms,qty))")
    new=dups=0
    with localcontext() as ctx, db:
        ctx.prec=60
        # Constant virtual position sizes (not orders, not a trading strategy).
        for t in sorted(matching):
            r,p=official[t]
            for base in (D(".01"),D(".1"),D(1),D(10)):
                for sign in (1,-1):
                    q=base*sign;flow=-q*p*r
                    assert F(flow)==-F(q)*F(p)*F(r)
                    record=(t,str(q),str(flow),str(r),str(p))
                    old=db.execute("select * from settlement where ts_ms=? and qty=?",record[:2]).fetchone()
                    if old is None:db.execute("insert into settlement values(?,?,?,?,?)",record);new+=1
                    elif old==record:dups+=1
                    else:raise ValueError("SETTLEMENT_CONFLICT")
    assert db.execute("pragma integrity_check").fetchone()==("ok",)
    total=db.execute("select count(*) from settlement").fetchone()[0];db.close()
    assert total==8*len(matching)
    return dict(status="L1_YEAR_ASSOCIATED_FUNDING_RECONCILIATION",mark_hourly_rows=len(mark),archive_funding_rows=len(rate),official_funding_rows=len(official),exact_time_rate_matches=len(matching),archive_only=len(set(rate)-set(official)),official_only=len(set(official)-set(rate)),rate_disagree=len(common)-len(matching),matched_with_hourly_proxy=hourly,non_aligned_settlements=not_aligned,official_mark_differs_hour_open=diff,official_mark_outside_hour_range=outside,virtual_funding_postings=total,new=new,duplicates=dups,real_orders=0,raw_rows_public=0,scope="Constant hypothetical quantities and exact arithmetic only; fee, market depth, actual position, historical margin/liquidation and strategy evaluation not established. Binance Vision CC BY-NC-SA 4.0 and official fundingRate API.")
if __name__=="__main__":print(json.dumps(run(P/"btc-year-funding-private.sqlite"),sort_keys=True,indent=2))
