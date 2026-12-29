"""Pre-run compatibility controls; no CSV/archive opened and no scoring."""
import json,runpy,sys
from pathlib import Path
from hashlib import sha256
from df_fr_runtime.contract import canonical,digest
from df_fr_runtime import monthly_declared as M
root=Path(sys.argv[1]);sys.path.insert(0,str(root))
script=root/"capture-producer.py";assert sha256(script.read_bytes()).hexdigest()=="4194c8b3ece9603aeffeeaa377fdb5d6138961e24d659e05e6a1c3289aabb789"
a=runpy.run_path(str(script));tick=a["decimal_tick"];columns=a["columns"]
for t,x in (("0.01",1),("-0.25",-25),("12.34",1234),("0",0),(" .50 ",50)):
 assert tick(t)==x
negative=[]
for t in ("-99.99","-999","NaN","1.234","1e-2","-100","99999",""):
 try:tick(t)
 except ValueError:negative.append(t)
 else:raise AssertionError("expected rejection")
assert columns(["","0","Lo20","Qnt2","Qnt3","Qnt4","Hi20"])==[1,2,3,4,5,6]
try:columns(["","DP","Lo20","Qnt2","Qnt3","Qnt4","Hi20"])
except ValueError:negative.append("ambiguous_DP_header")
else:raise AssertionError("expected header rejection")
p=json.loads((root/"protocol.json").read_bytes());assert digest(p)==a["PROTOCOL_SHA"];ctx=a["context"](p);M.context(ctx)
for c in p["producer"]["grammar"]:assert sum(M.weights(c["weights"]))==1
assert sha256(Path(M.__file__).read_bytes()).hexdigest()==p["monthly_declared_sha256"]
r={"status":"PRE_RUN_EXACT_UNIT_AND_HEADER_CONTROLS_ONLY","positive_controls":6,"negative_controls":len(negative),"raw_source_reads":0,"actual_market_values_parsed":0,"primary_worker_runs":0,"producer_runs":0,"cash_proxy":"EXPLICIT_ZERO_NOT_SOURCE","initial_full_risk_l1":2,"prior_D_P_cost_parity":False,"protocol_sha256":digest(p),"context_sha256":digest(ctx),"source_contract_sha256":p["source_contract_sha256"],"formal_qualification":"NOT_EVALUATED"}
with (root/"preflight-safe-receipt.json").open("xb") as f:f.write(canonical(r))
print(json.dumps({"receipt_sha256":sha256(canonical(r)).hexdigest(),"receipt":r},sort_keys=True))
