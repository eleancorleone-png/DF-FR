"""Private typed hourly candle catalog, provenance and explicit gap inventory."""
import csv,sqlite3,json,hashlib,zipfile,io,datetime as dt
from pathlib import Path
from collections import defaultdict
P=Path(__file__).resolve().parent
def run(path):
    manifest=json.loads((P/"manifest-private.json").read_text());assert len(manifest)==24
    db=sqlite3.connect(path);db.execute("pragma synchronous=FULL")
    db.execute("create table if not exists bar (symbol text,ts_ms integer,open text,high text,low text,close text,volume text,quote_volume text,source_sha256 text,primary key(symbol,ts_ms))")
    adds=dups=0
    with db:
        for x in manifest:
            if not x["status"].startswith("VERIFIED"):continue
            f=P/f'{x["asset"]}-1h-{x["month"]}.zip';raw=f.read_bytes();assert hashlib.sha256(raw).hexdigest()==x["sha256"]
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                rows=list(csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))))
            if rows[0][0]=="open_time":rows=rows[1:]
            assert len(rows)==x["actual"]
            for r in rows:
                v=(x["asset"],int(r[0]),*r[1:6],r[7],x["sha256"])
                old=db.execute("select * from bar where symbol=? and ts_ms=?",v[:2]).fetchone()
                if old is None:db.execute("insert into bar values(?,?,?,?,?,?,?,?,?)",v);adds+=1
                else:
                    if old!=v:raise ValueError("CONFLICTING_PROVENANCE")
                    dups+=1
    assert db.execute("pragma integrity_check").fetchone()==("ok",)
    summary={};alltimes={}
    for a in ("BTCUSDT","ETHUSDT"):
        ts=[x[0] for x in db.execute("select ts_ms from bar where symbol=? order by ts_ms",(a,))]
        assert len(ts)==len(set(ts))
        segments=[];begin=None;prev=None
        for t in ts:
            if prev is None or t!=prev+3600000:
                if prev is not None:segments.append((begin,prev))
                begin=t
            prev=t
        if prev is not None:segments.append((begin,prev))
        longest=max(((b-a)//3600000+1 for a,b in segments),default=0)
        # Count only exact contiguous hourly intervals; never bridge gap.
        full_days=sum(1 for t in ts if t%86400000==0 and all(t+i*3600000 in set_ts for i in range(24))) if (set_ts:=set(ts)) else 0
        alltimes[a]=set_ts
        summary[a]=dict(rows=len(ts),segments=len(segments),longest_contiguous_hours=longest,complete_utc_days=full_days)
    common=len(alltimes["BTCUSDT"]&alltimes["ETHUSDT"])
    total=db.execute("select count(*) from bar").fetchone()[0];db.close()
    assert total==sum(x["rows"] for x in summary.values())
    return dict(status="L1_PRIVATE_TYPED_YEAR_CATALOG",symbols=summary,common_observed_hours=common,total_rows=total,new=adds,duplicates=dups,raw_rows_public=0,real_orders=0,scope="Price/quote-volume coverage only; no historical mark/funding/fee/book or formal M6 proof. Disjoint segments retained.")
if __name__=="__main__":print(json.dumps(run(P/"year-private.sqlite"),sort_keys=True,indent=2))
