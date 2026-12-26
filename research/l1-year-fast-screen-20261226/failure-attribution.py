"""Development-only diagnostic, no validation/test access."""
import json,numpy as np
from pathlib import Path
P=Path(__file__).resolve().parent
s=json.loads((P/"fast-screen-year-private.json").read_text());assert "validation_return" not in s and "test_return" not in s
r=np.array(s["development_returns"]);dd=np.array(s["development_drawdowns"]);fams=[x[0] for x in s["candidate_list"]]
out={}
for f in sorted(set(fams)):
    mask=np.array([x==f for x in fams]);a=r[:,mask];b=dd[:,mask]
    out[f]=dict(points=int(mask.sum()),positive_low_cost=int(sum(a[0]>0)),positive_high_cost=int(sum(a[1]>0)),positive_both=int(sum(np.min(a,axis=0)>0)),positive_both_minus_adverse_drawdown=int(sum(np.min(a,axis=0)-np.max(b,axis=0)>0)),negative_both=int(sum(np.max(a,axis=0)<0)))
print(json.dumps(dict(status="L1_DEVELOPMENT_FAILURE_ATTRIBUTION",families=out,validation_read=False,test_read=False,real_orders=0,raw_rows_public=0,scope="Counts over parameter points, not independent tests; only development outcomes; no new candidate chosen or qualification."),sort_keys=True,indent=2))
