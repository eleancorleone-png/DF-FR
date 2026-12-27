"""X07a historical real-real reference diagnostic, preregistered at 89ed6a9.
No prices, individual returns, scale parameter or single-anchor output.
Coin Metrics, Inc., CC BY-NC 4.0. Non-commercial research only.
"""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import math
import statistics
from pathlib import Path

PIN = {
    "BTC": (2482497, "06495ff8e643432e6948b7b4686ce44fc106217287dabdc1b38351d9ddec46c3", "5e50f336d268e1f3a38e9885b5aaef36de529700"),
    "ETH": (2121732, "46b18f3df967405374b1f6ee8a3d11ee1b7a5b176ac9fb4342caf6bf8648f2cc", "d8e4f389b37626f432a923805e5cc5fa2ad5490b"),
}
SOURCE_COMMIT = "f1a36afb962731c387bb03982758ab0103063da5"
PROTOCOL_COMMIT = "89ed6a990c8ac09fd4500def9f5e5edb65a1b4cb"
PROTOCOL_BLOB = "6e86e4e8a4d06aaaa2423476174b454949c96b69"
START = dt.date(2017, 1, 1)
END = dt.date(2025, 12, 31)
DAY = dt.timedelta(days=1)
TOL = 1e-12

class Hold(Exception):
    pass

def need(ok, reason):
    if not ok:
        raise Hold(reason)

def read_bytes(path, asset):
    raw = path.read_bytes()
    n, sha, blob = PIN[asset]
    need(len(raw)==n and hashlib.sha256(raw).hexdigest()==sha and
         hashlib.sha1(f"blob {len(raw)}".encode()+bytes([0])+raw).hexdigest()==blob,
         "SOURCE_PIN_MISMATCH")
    return raw

def read_panel(raw):
    prices = {}
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    need(reader.fieldnames is not None and set(("time","PriceUSD")) <= set(reader.fieldnames), "SOURCE_COLUMNS")
    for row in reader:
        t = dt.datetime.fromisoformat(row["time"].replace("Z","+00:00"))
        d = t.date()
        if not START <= d <= END:
            continue
        need((t.hour,t.minute,t.second,t.microsecond)==(0,0,0,0) and
             (t.utcoffset() is None or t.utcoffset()==dt.timedelta(0)), "DATE_NOT_UTC_MIDNIGHT")
        need(d not in prices, "DUPLICATE_DATE")
        v = float(row["PriceUSD"])
        need(math.isfinite(v) and v>0, "NONPOSITIVE_OR_NONFINITE_PRICE")
        prices[d] = v
    dates = [START+i*DAY for i in range((END-START).days+1)]
    need(sorted(prices)==dates, "MISSING_DATE")
    returns = {d: math.log(prices[d])-math.log(prices[d-DAY]) for d in dates[1:]}
    cal = [abs(returns[d]) for d in dates[1:] if d.year==2017]
    need(len(cal)==364 and all(math.isfinite(v) for v in returns.values()), "CALIBRATION_COUNT_OR_RETURNS")
    m = statistics.median(cal)
    need(math.isfinite(m) and m>0, "CALIBRATION_SCALE_INVALID")
    blocks={}
    for year in range(2018,2026):
        first=dt.date(year,1,1)
        for q in range(4):
            x=[returns[first+(90*q+i)*DAY]/m for i in range(90)]
            need(len(x)==90 and all(math.isfinite(v) for v in x), "BLOCK_INVALID")
            blocks[year,q]=x
    return blocks, len(dates)

def pearson(a,b):
    need(len(a)==len(b)==89, "ACF_COUNT")
    ma=math.fsum(a)/len(a); mb=math.fsum(b)/len(b)
    u=[x-ma for x in a]; v=[x-mb for x in b]
    uu=math.fsum(x*x for x in u); vv=math.fsum(x*x for x in v)
    if uu==0 or vv==0:
        return None
    rho=math.fsum(x*y for x,y in zip(u,v))/math.sqrt(uu*vv)
    need(math.isfinite(rho) and abs(rho)<=1+TOL, "ACF_INVALID")
    return rho

def acf(x):
    ax=[abs(v) for v in x]
    return pearson(ax[:-1],ax[1:])

def w1(x,y):
    need(len(x)==len(y)==90,"W1_COUNT")
    return math.fsum(abs(a-b) for a,b in zip(sorted(x),sorted(y)))/90

def sign(v):
    return 0 if abs(v)<=TOL else (1 if v>0 else -1)

def summarize(rows):
    cells={"W_POS_T_POS":0,"W_POS_T_NEG":0,"W_NEG_T_POS":0,"W_NEG_T_NEG":0}
    n_tie=n_invalid=0
    n_w_tie=n_t_tie=0
    vals={k:[] for k in ("W_A","W_B","T_A","T_B")}
    for r in rows:
        for k in vals:
            if r[k] is not None:
                vals[k].append(r[k])
        if r["T_A"] is None or r["T_B"] is None:
            n_invalid+=1
            continue
        sw=sign(r["W_A"]-r["W_B"])
        st=sign(r["T_A"]-r["T_B"])
        if sw==0: n_w_tie+=1
        if st==0: n_t_tie+=1
        if sw==0 or st==0:
            n_tie+=1
        else:
            cells["W_"+("POS" if sw>0 else "NEG")+"_T_"+("POS" if st>0 else "NEG")]+=1
    comparable=sum(cells.values())
    discordant=cells["W_POS_T_NEG"]+cells["W_NEG_T_POS"]
    need(comparable+n_tie+n_invalid==len(rows),"CLASSIFICATION_PARTITION")
    return {"anchors":len(rows),"comparable":comparable,"discordant":discordant,
            "discordance_fraction":discordant/comparable if comparable else None,
            "tie_anchors":n_tie,"marginal_tie_anchors":n_w_tie,"temporal_tie_anchors":n_t_tie,
            "invalid_acf_anchors":n_invalid,"paired_direction_cells":cells,
            "distance_means":{k:math.fsum(v)/len(v) if v else None for k,v in vals.items()},
            "distance_counts":{k:len(v) for k,v in vals.items()}}

def run(btc,eth):
    # Verify BOTH complete bytes before interpreting any input values.
    raws={a:read_bytes(p,a) for a,p in (("BTC",btc),("ETH",eth))}
    panels={}; coverage={}
    for asset, raw in raws.items():
        panels[asset], coverage[asset]=read_panel(raw)
    records=[]
    self_checks={"marginal":0,"temporal":0}
    for year in range(2018,2026):
        for asset in ("BTC","ETH"):
            other="ETH" if asset=="BTC" else "BTC"
            for q in range(3):
                x=panels[asset][year,q]
                a=panels[asset][year,q+1]
                b=panels[other][year,q]
                need(w1(x,x)==0,"SELF_W1")
                self_checks["marginal"]+=1
                tx=acf(x); ta=acf(a); tb=acf(b)
                if tx is not None:
                    need(abs(tx-tx)==0,"SELF_ACF")
                    self_checks["temporal"]+=1
                records.append({"year":year,"asset":asset,"W_A":w1(x,a),"W_B":w1(x,b),
                                "T_A":abs(tx-ta) if tx is not None and ta is not None else None,
                                "T_B":abs(tx-tb) if tx is not None and tb is not None else None})
    need(len(records)==48,"ANCHOR_COUNT")
    total=summarize(records)
    n=total["comparable"]; d=total["discordant"]
    status="UNKNOWN_INSUFFICIENT_COMPARABLE" if n<40 else (
        "SUPPORT_DESCRIPTIVE_RANK_CONFLICT" if 3*d>=n else "NO_SUPPORT_DESCRIPTIVE_RANK_CONFLICT")
    return {"id":"X07a","status":status,"source_commit":SOURCE_COMMIT,
            "protocol_commit":PROTOCOL_COMMIT,"protocol_blob":PROTOCOL_BLOB,
            "source_receipts":{a:{"bytes":PIN[a][0],"sha256":PIN[a][1],"git_blob":PIN[a][2],
                                  "selected_daily_closes":coverage[a],"calibration_returns":364,
                                  "evaluation_blocks":32,"returns_per_block":90} for a in PIN},
            "script_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "self_zero_checks":self_checks,"total":total,
            "by_year":{str(y):summarize([r for r in records if r["year"]==y]) for y in range(2018,2026)},
            "by_asset":{a:summarize([r for r in records if r["asset"]==a]) for a in PIN},
            "scope":"Historical fixed-vintage noncommercial descriptive only; no independent OOS, no execution, no strategy or fit. Cross-asset and reused-block dependence; no p-values. First publication UNKNOWN.",
            "attribution":"Coin Metrics, Inc. (https://github.com/coinmetrics/data/tree/"+SOURCE_COMMIT+"), CC BY-NC 4.0 (https://creativecommons.org/licenses/by-nc/4.0/). Modified: date restriction, log returns, historical scaling, aggregate distance statistics. No endorsement.",
            "raw_rows_exported":0,"real_orders":0,"esa_granted":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--btc",type=Path,required=True)
    p.add_argument("--eth",type=Path,required=True)
    a=p.parse_args()
    try:
        out=run(a.btc,a.eth)
    except Hold as e:
        print(json.dumps({"status":"HOLD","reason":str(e),"raw_rows_exported":0},sort_keys=True))
        return 2
    except (OSError,ValueError,KeyError,OverflowError,TypeError):
        print(json.dumps({"status":"HOLD","reason":"READ_OR_PARSE_FAILURE","raw_rows_exported":0},sort_keys=True))
        return 2
    print(json.dumps(out,sort_keys=True,indent=2,allow_nan=False))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
