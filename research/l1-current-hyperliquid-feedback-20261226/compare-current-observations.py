"""Two actual consecutive public hourly-candle observations, before/after funding score."""
import json,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent;old=Path("/workspace/shared/df-fr-native-public-observation-20261226")
def load(p):
 a=json.loads((p/"current-hl-acquisition.json").read_text());raw=(p/"current-hl-candle-private.json").read_bytes();assert hashlib.sha256(raw).hexdigest()==a["candle"]["sha256"];return a,{int(x["t"]):x for x in json.loads(raw)}
a,A=load(old);b,B=load(P);common=sorted(set(A)&set(B));assert b["cutoff_ms"]>=a["cutoff_ms"] and a["book"]["received_utc"]<b["book"]["received_utc"]
print(json.dumps(dict(status="L1_ACTUAL_AFTER_TARGET_FEEDBACK_OVERLAP",prior_observation_utc=a["book"]["received_utc"],new_observation_utc=b["book"]["received_utc"],prior_completed=len(A),new_completed=len(B),overlap=len(common),exact_overlap=sum(A[t]==B[t] for t in common),new_completed_hours=len(set(B)-set(A)),removed_old_hours=len(set(A)-set(B)),actual_qualifying_strategy_count=0,real_orders=0,raw_rows_public=0,scope="Actual public observation after scored funding target; completed-hour continuity, no raw price disclosure or real trading."),sort_keys=True,indent=2))
