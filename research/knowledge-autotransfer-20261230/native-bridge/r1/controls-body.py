B=[]
def check(n,f,err=None):
 try:
  z=f()
  if err:raise AssertionError("accepted "+n)
  assert z is True,n
 except research.ResearchExperimentError as e:
  if str(e)!=err:raise
 B.append(n)
o=bridge._obj(impl,raws);s=bridge._parse(o,impl,raws);r=bridge._wrap(s,result)
check("existing_native_experiment_spec_subclass",lambda:isinstance(s,research.ExperimentSpec))
check("capture_canonical",lambda:bridge._capture(o["protocol_sha256"],impl,o["seed"],o["seed_version"],o["budget_version"],o["budget_sha256"],impl,raws)==native.canonical(o))
check("fixed_spec_sha",lambda:s.spec_sha256==native.digest(o))
check("native_task_key_shape",lambda:len(native.digest([s.experiment_id,s.branch,s.run_id]))==64)
check("exact_archived_result_hash",lambda:native.digest(result)==bridge.EXPECTED_RESULT_SHA)
check("exact_receipt_verified_no_economic_rerun",lambda:bridge._verify(s,r,impl,raws))
check("formal_scope",lambda:r["qualification"]=="NOT_EVALUATED" and not r["esa_granted"] and not r["real_execution_authorized"] and r["real_orders"]==0 and not r["historical_data_access"] and r["decision_eligible"] is False)
for k in raws:
 bad=dict(raws);bad[k]+=b" "
 check("tamper_"+k,lambda:bridge._parse(o,impl,bad),"KNOWLEDGE_RESOURCE_PIN")
bad=dict(raws);del bad["knowledge_sr01_source.txt"]
check("missing_fixed_family_resource",lambda:bridge._parse(o,impl,bad),"KNOWLEDGE_RESOURCE_SET")
for k,v in [("schema","wrong"),("run_id","different"),("seed",712),("budget_sha256","0"*64),("protocol_sha256","0"*64),("implementation_sha256","0"*64),("scope","LIVE"),("extra",True)]:
 wrong=dict(o);wrong[k]=v;check("wrong_spec_"+k,lambda:bridge._parse(wrong,impl,raws),"KNOWLEDGE_FIXED_SPEC")
check("capture_wrong_budget",lambda:bridge._capture(o["protocol_sha256"],impl,o["seed"],o["seed_version"],o["budget_version"],"0"*64,impl,raws),"KNOWLEDGE_CAPTURE_PIN")
for k,v in [("status","OTHER"),("formal_acceptance","PASSED"),("decision_eligible",True),("qualification","QUALIFIED"),("result_sha256","0"*64),("real_orders",1),("spec_sha256","0"*64)]:
 wrong=dict(r);wrong[k]=v;check("wrong_receipt_"+k,lambda:not bridge._verify(s,wrong,impl,raws))
wrong=copy.deepcopy(r);wrong["result"]["daily_generation_trials"][0]["arms"]["FEEDBACK"]["reference_steps"]+=1;wrong["result_sha256"]=native.digest(wrong["result"])
check("tampered_result_with_recomputed_digest",lambda:not bridge._verify(s,wrong,impl,raws))
check("wrong_expected_implementation",lambda:not bridge._verify(s,r,"0"*64,raws))
check("wrong_receipt_resource",lambda:not bridge._verify(s,r,impl,bad))
check("wrong_spec_type",lambda:not bridge._verify(dataclasses.replace(s,run_id="wrong"),r,impl,raws))
for wrong in (711.0,True,"711"):
 check("capture_seed_type_"+type(wrong).__name__,lambda:bridge._capture(o["protocol_sha256"],impl,wrong,o["seed_version"],o["budget_version"],o["budget_sha256"],impl,raws),"KNOWLEDGE_CAPTURE_TYPES")
print(json.dumps({"status":"PASS_IN_MEMORY_NATIVE_CONTRACT_BRIDGE_ONLY","controls":B,"control_count":len(B),
 "bridge_sha256":impl,"protocol_sha256":bridge.PROTOCOL_SHA,"spec":o,"spec_sha256":s.spec_sha256,
 "task_key":native.digest([s.experiment_id,s.branch,s.run_id]),"result_sha256":r["result_sha256"],"receipt_sha256":native.digest(r),"receipt_plan":s.plan(),
 "native_source_ref":"6f767aece5fe0c38108c7c150bc4ac2c7a86a3f2",
 "native_contract_blob":"434a5b9355da5d566855b10ea81ffa1eb35f56b0","native_experiment_blob":"62d8c4a28f5b5135fb06ffc28bd52c9f41670f7c",
 "source_family":"archived earlier Faber pre-score native contract; current dailyproto1 dispatch patch reviewed, not installed",
 "synthetic_economics_rerun":False,"worker_submitted":False,"worker_persistent_commit":False,"actual_market":0,"real_orders":0},sort_keys=True,separators=(",",":"),allow_nan=False))
