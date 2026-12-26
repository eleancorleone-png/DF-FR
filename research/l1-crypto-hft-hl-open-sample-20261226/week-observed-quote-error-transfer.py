"""Exploratory chronological transfer of empirical quote-print error envelope; no independent holdout.
CryptoHFTData, pinned CC BY-NC 4.0 week; no account or simulated orders.
"""
import json,math
from pathlib import Path
P=Path(__file__).resolve().parent
r=json.loads((P/"week-observed-trade-quote-calibration-private.json").read_text());assert len(r)==10063
def err(x):return abs(x["tape_minus_quote_signed_bp"])
cal=[x for x in r if x["day"]<"2026-12-07"];later=[x for x in r if x["day"]>="2026-12-07"]
assert len(cal)+len(later)==10063 and len({x["day"] for x in cal})==4 and len({x["day"] for x in later})==3
def quantile(a,p):
    a=sorted(a);return a[math.ceil(len(a)*p)-1]
out=[]
for p in (.50,.90,.95,.99):
    q=quantile([err(x) for x in cal],p)
    def agg(g):return dict(n=len(g),within=sum(err(x)<=q for x in g),coverage=sum(err(x)<=q for x in g)/len(g))
    out.append(dict(calibration_quantile=p,threshold_bp=q,calibration=agg(cal),later=agg(later),later_daily=[dict(day=d,**agg([x for x in later if x["day"]==d])) for d in sorted({x["day"] for x in later})]))
print(json.dumps(dict(status="L1_CHRONOLOGICAL_QUOTE_ERROR_ENVELOPE_DIAGNOSTIC",calibration_days=4,later_days=3,results=out,raw_rows_public=0,real_orders=0,scope="First four vs remaining three days; same provided sample already partly explored; empirical quantiles are not proven fill error distributions or guaranteed bounds; no independent validation or probability claim."),sort_keys=True,indent=2))
