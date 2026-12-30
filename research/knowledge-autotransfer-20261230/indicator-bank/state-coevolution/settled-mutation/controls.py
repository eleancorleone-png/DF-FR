import json,types,hashlib,copy
a=json.loads("".join(json.loads(input()) for _ in range(241)))
r3=types.ModuleType("r3");exec(a["r3"],r3.__dict__)
q=types.ModuleType("intake");exec(a["intake"],q.__dict__)
n=96;source=r3.fixture(4047,n);epoch=20000*q.DAY
b={"source_id":"ARTIF_RECEIPT_1","venue":"ARTIFICIAL","instrument":"FIXTURE_A","product":"SPOT","timeframe_seconds":86400,"base_unit":"base_qty","boot_id":"ARTIF_BOOT_01","clock_state":"ARTIFICIAL_SAME_BOOT","source_lock_sha256":"a"*64}
raw=[]
for i,r in enumerate(source):
 end=epoch+(i+1)*q.DAY;lag=10+(i%13)*731;rx=1000000+(i+1)*q.DAY*1000000+lag*1000000
 raw.append({"index":i,"open_ms":end-q.DAY,"end_exclusive_ms":end,"received_wall_ms":end+lag,"received_mono_ns":rx,
             "commit_wall_ms":end+lag+(i%5)+1,"commit_mono_ns":rx+(i%5+1)*1000000,"closed":True,"ohlc":[str(r[k]) for k in ("open","high","low","close")],"base_qty":str(r["base_qty"])})
def receipt(rows):return {"schema":q.SCHEMA,"binding":b,"rows":rows}
def build(rec,pin=None):return q.build_from_receipt(a["r3"],a["core"],a["sources"],a["desc"],rec,q.dig(rec) if pin is None else pin,b)
m=types.ModuleType("mut");exec(a["mutation"],m.__dict__)
rec=receipt(raw[:72]);s=build(rec);checks={}
def check(ok,k):
 assert ok,k
 checks[k]=checks.get(k,0)+1
def reject(fn,k):
 try:fn()
 except (ValueError,TypeError,KeyError):check(True,k);return
 raise AssertionError(k)
fb=[];w=[0.,1.];step=s.env["economic"]["step"];cid=r3.identity(["term","b",True],s.entries,s.env["ast"]["PRIM"])
for i in range(71):
 x=s.witness(i);ss=s.snapshot(i,x["commit_wall_ms"]+1,x["commit_mono_ns"]+1)
 if i<68:
  p0=s.rows[i+1];p1=s.rows[i+2];movement=p1["close"]/p0["close"]-1
  net,turn,w=step([1.,0.],w,[movement,0.],.0025,first=False)
  z=s.witness(i+2)
  e={"snapshot_id":ss["identity"],"origin_index":i,"available_ms":z["commit_wall_ms"]+2,"available_mono_ns":z["commit_mono_ns"]+2,"net":net,"candidate_id":cid}
  e["settlement_id"]=q.dig(e);fb.append(e)
valid=[e for e in fb if s._records[e["origin_index"]]["valid"]]
x=valid[0];z=s.witness(x["origin_index"]+2)
reject(lambda:m.propose_settled_mutation(s,70,[{**x,"available_ms":z["commit_wall_ms"]}],a["core"]),"no_source_commit_backdate")
reject(lambda:m.propose_settled_mutation(s,70,[{**x,"available_mono_ns":z["commit_mono_ns"]}],a["core"]),"no_mono_backdate")
reject(lambda:m.propose_settled_mutation(s,70,[{**x,"available_ms":s._records[70]["decision_ms"]}],a["core"]),"same_decision")
reject(lambda:m.propose_settled_mutation(s,70,[{**x,"snapshot_id":"f"*64}],a["core"]),"origin_identity")
reject(lambda:m.propose_settled_mutation(s,70,[x,x],a["core"]),"duplicates")
check(m.propose_settled_mutation(s,70,[{**x,"candidate_id":format(j,"064x"),"settlement_id":format(j,"064x")} for j in range(8)],a["core"]) is None,"distinct_origin")
old=s._records[70]["recipe_id"]
line=m.propose_settled_mutation(s,70,fb,a["core"])
check(line is not None and line["parent"]==old and line["effective_index"]==71,"new_recipe")
check(line["distinct_mature_origins"]==len(valid) and line["feedback_count"]==len(valid),"distinct_origin_count")
check(line["feedback_ids"]==[q.dig(e) for e in valid],"full_settlement_identity")
x=s.witness(71);last=s.snapshot(71,x["commit_wall_ms"]+1,x["commit_mono_ns"]+1)
check(last["recipe_id"]==line["child"] and s._records[70]["recipe_id"]==old,"next_only")
out={"checks":checks,"lineage":line,"final_recipe":last["recipe_id"],"native_admission":"HOLD"}
print("SOURCE_SHA",hashlib.sha256(a["mutation"].encode()).hexdigest());print("RECEIPT_SHA",hashlib.sha256(q.canon(out)).hexdigest(),len(q.canon(out)))
print("SUMMARY",json.dumps({"checks":checks,"total":sum(checks.values()),"promoted":line["promoted"],"distinct":line["distinct_mature_origins"],"feedback_count":line["feedback_count"],"native_admission":"HOLD"}))
