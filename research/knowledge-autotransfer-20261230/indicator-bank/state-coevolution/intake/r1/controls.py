import json,types,hashlib,copy
a=json.loads("".join(json.loads(input()) for _ in range(238)))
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
rec=receipt(raw[:72]);s=build(rec);checks={}
def check(ok,k):
 assert ok,k
 checks[k]=checks.get(k,0)+1
def reject(fn,k):
 try:fn()
 except (ValueError,TypeError,KeyError):check(True,k);return
 raise AssertionError(k)
env,pins=r3.load(a["sources"]);cat=r3.catalog(pins,r3.source_descriptors(a["desc"]));expected=r3.bank(source,env,cat)
for k,v in s.bank.items():check(v==expected[k][:72],"exact_original_math_prefix")
for i in range(72):
 w=s.witness(i);snap=s.snapshot(i,w["commit_wall_ms"]+1,w["commit_mono_ns"]+1)
 check(snap["source_row_commit_mono_ns"]==w["commit_mono_ns"] and snap["available_ms"]==w["commit_wall_ms"] and snap["decision_ms"]>snap["available_ms"],"actual_not_retimestamped")
 check(s.rows[i]["close_ms"]==raw[i]["end_exclusive_ms"],"actual_epoch")
 check(snap["source_receipt_pin"]==q.dig(receipt(raw[:i+1])),"causal_prefix_pin")
 for k,f in snap["features"].items():check(f["available_ms"] is None or f["available_ms"]<snap["decision_ms"],"feature_witness")
newrec=receipt(raw);new=q.extend_verified_receipt(s,a["r3"],a["core"],a["sources"],a["desc"],newrec,q.dig(newrec),b)
for i in range(s.n):check(new._records[i]==s._records[i],"extension_old_snapshot_identity")
for k,v in new.bank.items():check(v==expected[k],"all_source_values_parity")
direct=build(newrec)
for i in (28,55,70):
 w=direct.witness(i);check(direct.snapshot(i,w["commit_wall_ms"]+1,w["commit_mono_ns"]+1)==s._records[i],"full_vs_prefix_state_identity")
for i in range(s.n,new.n):
 w=new.witness(i);new.snapshot(i,w["commit_wall_ms"]+1,w["commit_mono_ns"]+1)
check(s.n==72 and new.n==96 and s.scope==new.scope and s._recipes==new._recipes,"append_nonmutating_same_scope")
check(any(v["valid"] for v in new._records.values()),"valid_continuous_state")
reject(lambda:build(rec,"0"*64),"digest_pin")
tam=copy.deepcopy(rec);tam["binding"]["instrument"]="UNKNOWN";reject(lambda:build(tam),"binding_pin")
for fld,val,k in [("end_exclusive_ms",1,"bad_close"),("received_wall_ms",raw[3]["end_exclusive_ms"],"early_receive"),("received_mono_ns",raw[2]["commit_mono_ns"],"mono_reset"),("base_qty","NaN","nonfinite"),("ohlc",["1","1","2","1"],"bad_ohlcv"),("closed",False,"not_closed")]:
 tam=copy.deepcopy(rec);tam["rows"][3][fld]=val;reject(lambda:build(tam),k)
tam=copy.deepcopy(rec);tam["rows"][2]["ohlc"][3]="101"
reject(lambda:q.extend_verified_receipt(s,a["r3"],a["core"],a["sources"],a["desc"],{**newrec,"rows":tam["rows"]+raw[72:]},q.dig({**newrec,"rows":tam["rows"]+raw[72:]}),b),"rewritten_prefix")
tam=copy.deepcopy(rec);tam["binding"]["clock_state"]="HOLD";reject(lambda:q.build_from_receipt(a["r3"],a["core"],a["sources"],a["desc"],tam,q.dig(tam),tam["binding"]),"absolute_clock_hold")
tam=copy.deepcopy(rec);tam["binding"]["timeframe_seconds"]=86400.0;reject(lambda:q.build_from_receipt(a["r3"],a["core"],a["sources"],a["desc"],tam,q.dig(tam),tam["binding"]),"float_cadence")
reject(lambda:q.build_from_receipt(a["r3"]+" ",a["core"],a["sources"],a["desc"],rec,q.dig(rec),b),"r3_code_pin")
reject(lambda:q.build_from_receipt(a["r3"],a["core"]+" ",a["sources"],a["desc"],rec,q.dig(rec),b),"core_code_pin")
w=new.witness(95);reject(lambda:new.snapshot(95,w["commit_wall_ms"],w["commit_mono_ns"]+1),"same_wall")
reject(lambda:new.snapshot(95,w["commit_wall_ms"]+1,w["commit_mono_ns"]),"same_mono")
out={"checks":checks,"source_scope":"ARTIFICIAL_WITNESS_ONLY","old":s.n,"new":new.n,"source_values":0,"native_admission":"HOLD","snapshots":[new._records[i] for i in sorted(new._records)]}
print("SOURCE_SHA",hashlib.sha256(a["intake"].encode()).hexdigest());print("RECEIPT_SHA",hashlib.sha256(q.canon(out)).hexdigest(),len(q.canon(out)))
print("SUMMARY",json.dumps({"checks":checks,"total":sum(checks.values()),"valid":sum(v["valid"] for v in new._records.values()),"eligible":len(new.eligible),"native_admission":"HOLD"}))
