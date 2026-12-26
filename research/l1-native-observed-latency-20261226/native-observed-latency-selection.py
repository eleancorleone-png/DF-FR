"""Paired execution-cost diagnostic, explicitly no assumed cost or benefit for unfilled qty."""
import json,hashlib
from fractions import Fraction as F
from pathlib import Path
P=Path(__file__).resolve().parent
raw=(P/"native-observed-latency-v2-first-private.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="e104d315cdce3d425cc2308717b4eef6453e132a690f2423bda9125e8be66a15"
r=json.loads(raw)["rows"];assert len(r)==144
wraw=(P/"native-latency-inputs-private.json").read_bytes();assert hashlib.sha256(wraw).hexdigest()=="fbadacbe2295e927e66a297f319cc043819c5fe564600b4bc59cfcb76de22cc7"
w={x["decision_ns"]:x for x in json.loads(wraw)};a={(z["t"],z["sign"],z["seconds"]):z for z in r}
def cost(z):
 q=F(z["filled"]);assert q>0
 init=next(b for b in w[z["t"]]["snapshots"] if b["id"]==w[z["t"]]["initial_book_idx"]);mid=(F(init["asks"][0][0])+F(init["bids"][0][0]))/2
 return z["sign"]*(sum(F(x["qty"])*F(x["price"]) for x in z["fills"])/q-mid)/mid*10000
out=[]
for sec in (1,5):
 pairs=[(a[(t,s,0)],a[(t,s,sec)]) for t,s,k in a if k==sec]
 full=[(x,y) for x,y in pairs if F(x["filled"])==F(x["requested"]) and F(y["filled"])==F(y["requested"])]
 dl=[cost(y)-cost(x) for x,y in full]
 out.append(dict(delay_seconds=sec,pairs=len(pairs),both_full=len(full),other_pairs=len(pairs)-len(full),mean_paired_cost_delta_bp=float(sum(dl)/len(dl)),delayed_full_cost_lower=sum(v<0 for v in dl),delayed_full_cost_higher=sum(v>0 for v in dl),equal=sum(v==0 for v in dl),unfilled_opportunity_cost="UNKNOWN"))
print(json.dumps(dict(status="L1_NATIVE_LATENCY_PAIRED_FILL_SELECTION_DIAGNOSTIC",results=out,raw_rows_public=0,real_orders=0,scope="Compare only both-full native proxy outcomes; partial and zero fills retained as failures to execute intended quantity. Conditional better prices do not imply delay improves strategy outcomes. No actual execution/counterfactual opportunity cost."),sort_keys=True,indent=2))
