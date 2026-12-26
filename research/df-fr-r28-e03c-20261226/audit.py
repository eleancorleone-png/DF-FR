import json,pathlib,hashlib
from fractions import Fraction as F
P=pathlib.Path(__file__).parent
raw=(P/"freeze.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="041aa4b25b82ed6feec774f8764bf60bdb5d2160219e7acc66ea564a6ca01608";f=json.loads(raw)
r=json.loads((P/"native.json").read_bytes());assert len(r["arms"])==4
rows=0;matches=[]
for a in r["arms"]:
 name=a["arm_name"];sign=a["side"];assert a["callback_count"]==3 and a["denied"]==a["rejects"]==a["open_orders"]==0
 assert [x["index"] for x in a["rows"]]==f["arms"][name]
 q=[];fee=F(0)
 for z in a["rows"]:
  filled=F(z["filled"]);assert F(z["requested"])==F(f["quantity"]) and 0<=filled<=min(F(z["requested"]),F(z["target_size"]))
  assert F(z["leaves"])==F(f["quantity"])-filled and z["status"]==("FILLED" if filled==F(f["quantity"]) else "CANCELED")
  assert sum((F(x["qty"]) for x in z["fills"]),F(0))==filled
  for leg in z["fills"]:
   assert F(leg["price"])==F(f["ask"] if sign==1 else f["bid"]) and F(leg["fee"])==F(leg["qty"])*F(leg["price"])*F(f["fee"]) and leg["liquidity"]=="TAKER"
   fee+=F(leg["fee"])
  q.append(filled);rows+=1
 assert F(a["wallet"])==F(f["wallet"])-fee and F(a["position"])==sign*sum(q)
 plays=[k for k,v in f["predictions"].items() if list(map(F,v[name]))==q]
 assert "change_recognized_only_on_matching_attempt" in plays
 if name=="skip_middle":assert "every_observed_change_resets" not in plays
 matches.append({"side":sign,"arm":name,"prediction_matches":plays})
print(json.dumps({"status":"PASS_SCOPED_NATIVE_REPRODUCTION_OF_NO_PROBE_COUNTEREXAMPLE","native_arms":len(matches),"native_order_rows":rows,"matches":matches,"actual_market_data":False,"formal_m5":"HOLD","native_internal_mechanism":"INFERRED_NOT_INSPECTED"},sort_keys=True,indent=2))
