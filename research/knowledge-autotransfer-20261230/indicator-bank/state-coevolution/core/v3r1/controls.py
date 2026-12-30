import json,types,hashlib,sys,collections
a=json.loads("".join(json.loads(input()) for _ in range(229)))
r3=types.ModuleType("r3");exec(a["r3"],r3.__dict__)
q=types.ModuleType("core");exec(a["core"],q.__dict__)
s=q.build(r3,a["sources"],a["desc"]);rows=s.rows;step=s.env["economic"]["step"]
hold_id=r3.identity(["term","b",True],s.entries,s.env["ast"]["PRIM"]);fb=[];w=[0.,1.];obs=[];line=None;checks={}
def check(ok,k):
 assert ok,k
 checks[k]=checks.get(k,0)+1
for cut in (37,72,105):
 pref=r3.bank(rows[:cut],s.env,s.entries);full=s.bank
 for k,d in s.entries.items():
  if d["kind"]=="indicator":check(pref[k]==full[k][:cut],"all_33_prefix")
 _,agg1=q.aggregate_features(rows[:cut]);_,agg2=q.aggregate_features(rows)
 for j in range(cut):check(agg1[j]==agg2[j],"weekly_prefix")
for i in range(120):
 ss=s.snapshot(i);obs.append(ss)
 check(ss["available_ms"]<ss["decision_ms"],"receipt")
 if ss["calibration"] is not None:check(ss["calibration"]["end_index"]==i-1,"past")
 if i==70:
  sample=next(e for e in fb if obs[e["origin_index"]]["valid"])
  repeated=[{**sample,"candidate_id":format(t,"064x")} for t in range(8)]
  check(s.propose_mutation(i,repeated) is None,"distinct_origin_minimum_reject")
  line=s.propose_mutation(i,fb);print("MUTATION",line)
 for k,v in ss["features"].items():
  if k.startswith("week.") and v["available_ms"] is not None:check(v["available_ms"]==rows[((i+1)//7)*7-1]["available_ms"],"weekly_closed")
 if ss["valid"] and i>1 and obs[i-1]["valid"] and ss["recipe_id"]==obs[i-1]["recipe_id"]:check(s.distance(ss,obs[i-1]) is not None,"distance")
 if i+2<len(rows):
  r=rows[i+2]["close"]/rows[i+1]["close"]-1
  net,turn,w=step([1.,0.],w,[r,0.],.0025,first=False)
  fb.append({"snapshot_id":ss["identity"],"origin_index":i,"available_ms":rows[i+2]["available_ms"],"net":net,"candidate_id":hold_id})
receipt={"obs":obs,"lineage":s.lineage,"checks":checks}
print("SOURCE_SHA",hashlib.sha256(a["core"].encode()).hexdigest())
print("RECEIPT_SHA",hashlib.sha256(q.canon(receipt)).hexdigest(),len(q.canon(receipt)))
print("SUMMARY",json.dumps({"status":dict(collections.Counter(x["status"] for x in obs)),"eligible":len(s.eligible),"selected":sorted(set(k for x in obs for k in x["selected_feature_ids"])),"weekly_selected_count":sum(any(k.startswith("week.") for k in x["selected_feature_ids"]) for x in obs),"checks":checks,"lineage":len(s.lineage)}))
