import importlib.util,json
from pathlib import Path
p=Path(__file__).with_name("accrual-adapter.py"); spec=importlib.util.spec_from_file_location("ac",p);A=importlib.util.module_from_spec(spec);spec.loader.exec_module(A)
checks=0
def ok(v):
 global checks
 assert v;checks+=1
def refuse(fn):
 try:fn()
 except ValueError:return ok(True)
 raise AssertionError("not refused")
raw=b"Metadata only\n\nMonthly VW test\n,low,q2,q3,q4,high,excluded\n196307,1.2,-2.30,0.00,3,4.0,999\n196308,INVALID,INVALID,INVALID,INVALID,INVALID,999\n\nAnnual\n,low,q2,q3,q4,high,excluded\n1963,1,2,3,4,5,6\n"
m=A.metadata_only(raw);ok(len(m)==1 and m[0]["months"]==2 and m[0]["end"]==196308)
s={"metadata_receipt_sha256":"1"*64,"rights":"synthetic fixture","mapping":{"section_metadata":m[0],"quintile_indices":[1,2,3,4,5],"quintile_labels":["low","q2","q3","q4","high"]}}
ok(A.dataset(raw,s,[196307])==[[120,-230,0,300,400,0]])
refuse(lambda:A.dataset(raw,s,[196308]));refuse(lambda:A.dataset(raw,{**s,"mapping":{**s["mapping"],"quintile_indices":[1,1,3,4,5]}},[196307]));refuse(lambda:A.dataset(raw,{**s,"mapping":{**s["mapping"],"quintile_labels":["low","q2","q3","q4","wrong"]}},[196307]));refuse(lambda:A.dataset(raw,s,[196309]));refuse(lambda:A.decimal_tick("-99.99"));refuse(lambda:A.decimal_tick("0.001"))
ctx=A.context(s);cs,ids=A.candidates(ctx);A.M.context(ctx);ok(len(cs)==7==len(set(ids.values())) and len(ctx["development_months"])==384 and len(ctx["observation_months"])==354)
profile={"family":A.M.FAMILY,"role":"development","research_id":"FKD_AC_FULL_LABEL","context":ctx,"panel":{"source_contract_sha256":A.digest(s),"raw_capture_sha256":"2"*64,"availability":"EXPOSED_HISTORICAL_FIRST_AVAILABILITY_UNKNOWN","months":ctx["development_months"],"ticks":[[0]*6 for _ in ctx["development_months"]]},"candidates":cs,"arms":[{"name":"FULL_COHORT","candidate_ids":list(ids.values())}],"observation_policy":{"mode":"PREDECLARED_IDS_NOT_OUTCOME_SELECTION","ids":list(ids.values()),"reference_ids":[]}}
A.M.validate_dev(profile);lock=A.M.lock_from_dev(profile,[]);ok(len(lock["observation_ids"])==7 and lock["selection_evidence"]==[]);m=A.catalog(profile,"1.2.1");ok(m["profiles"][0]["budget"]["unique_paths"]==7 and m["profiles"][0]["budget"]["economics_evaluations"]==14)
fake={"state":"COMPLETED","receipt":{"result":{"lock":lock,"lock_sha256":A.digest(lock),"results":[{"candidate_id":i,"metrics":{"25":{"net_log":k/10}}} for k,i in enumerate(ids.values())]}}};ok(A.derive_nominee(profile,fake)==ids["CASH"])
print(json.dumps({"new_audit_protocol_controls":checks,"worker_runs":0,"economic_scoring_runs":0,"market_reads":0,"data_gets":0,"formal_qualification":"NOT_EVALUATED"}))

refuse(lambda:A.metadata_only(raw.replace(b"196307",b"202501").replace(b"196308",b"202502")))
refuse(lambda:A.metadata_only(raw.replace(b"196307",b"196300").replace(b"196308",b"196301")))
fake["receipt"]["result"]["results"].append(fake["receipt"]["result"]["results"][0]);refuse(lambda:A.derive_nominee(profile,fake));fake["receipt"]["result"]["results"].pop()
fake["receipt"]["result"]["results"][0]["metrics"]["25"]["net_log"]=float("nan");refuse(lambda:A.derive_nominee(profile,fake))
print(json.dumps({"total_new_audit_protocol_controls":checks,"worker_runs":0,"economic_scoring_runs":0,"market_reads":0,"data_gets":0}))
