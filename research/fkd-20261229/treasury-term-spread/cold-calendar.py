"""Independent calendar/source check and result identity checks, no return path recompute."""
import csv,hashlib,io,json
from datetime import date
from fractions import Fraction
from pathlib import Path
p=Path(__file__).resolve().parent
raw=(p/"curve.csv").read_bytes()
meta=json.loads((p/"capture-receipt.json").read_bytes())
assert hashlib.sha256(raw).hexdigest()==meta["sha256"]
rows=iter(csv.reader(io.StringIO(raw.decode("utf-8-sig"))));hdr=next(rows)
i,j,k=(hdr.index(x) for x in ("Date","3 Mo","10 Yr"));seen=set();sums={};counts={}
for row in rows:
    m,d,y=map(int,row[i].split("/"));y+=1900 if y>=90 else 2000
    t=date(y,m,d);assert 1990<=y<=2024 and t not in seen;seen.add(t)
    if (y,m)<(1991,11) or (y,m)>(2019,10):continue
    if row[j] in ("","N/A") or row[k] in ("","N/A"):continue
    s=Fraction(row[k])-Fraction(row[j]);key=y*12+m
    sums[key]=sums.get(key,0)+s;counts[key]=counts.get(key,0)+1
assert len(counts)==336 and all(15<=n<=23 for n in counts.values())
summary=json.loads((p/"economic-summary.json").read_bytes());assert sum(counts.values())==summary["source_rows_used"]
checks=0
for phase,y1,y2 in [("DEV",1992,2005),("OBS",2006,2019)]:
    q=[sums[y*12+m-2]<0 for y in range(y1,y2+1) for m in (1,4,7,10)]
    a=summary["phases"][phase]
    assert len(q)==56 and sum(q)==a["quarters_inverted"] and 56-sum(q)==a["quarters_not_inverted"];checks+=3
    r=a["results"];assert len(r)==18;checks+=1
    for arm in ("INVERT_D_ELSE_C","INVERT_C_ELSE_D","STATIC_EW6","STATIC_D","STATIC_C","CASH_ZERO"):
        z=[r[f"{arm}:{f}"] for f in (0,25,50)]
        assert z[0]["net_wealth"]>=z[1]["net_wealth"]>=z[2]["net_wealth"] and len(set(x["gross_drift_L1"] for x in z))==1;checks+=2
    assert abs(r["INVERT_D_ELSE_C:25"]["net_log"]-r["STATIC_EW6:25"]["net_log"]-a["primary_net_log_increment_25bp"])<1e-14;checks+=1
receipt={"status":"INDEPENDENT_SOURCE_CALENDAR_AND_RESULT_INVARIANTS_PASS","checks":checks+len(counts)+3,"source_months":len(counts),"source_rows_used":sum(counts.values()),"new_get":0,"economic_paths_rerun":0,"same_source_observation_historical":True}
with (p/"cold-calendar-receipt.json").open("x") as f:json.dump(receipt,f,indent=2);f.write("\n")
print(json.dumps(receipt))

