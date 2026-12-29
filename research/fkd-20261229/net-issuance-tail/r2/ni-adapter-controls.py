import importlib.util,json
from pathlib import Path
q=Path(__file__).with_name("ni-adapter.py");spec=importlib.util.spec_from_file_location("ni",q);A=importlib.util.module_from_spec(spec);spec.loader.exec_module(A)
n=0
def ok(v):
 global n
 assert v;n+=1
def refuse(fn):
 try:fn()
 except ValueError:return ok(True)
 raise AssertionError("not refused")
meta={"section_title":A.TITLE,"raw_header_line":A.HEADER,"column_count":17,"preamble_lines":["mock preamble"]}
lines=["mock preamble",A.TITLE,A.HEADER]
for m in A.months(196307,202412):
 values=[str(j) for j in range(1,8)]+["-999"]*10 if m==199307 else ["INVALID"]*17
 lines.append(str(m)+","+','.join(values))
raw="\n".join(lines).encode()
r=A.rows_only(raw,meta);ok(len(r)==738 and A.convert(r,[199307])==[[100,200,300,400,500,600,700,0]])
refuse(lambda:A.convert(r,[200907]))
refuse(lambda:A.rows_only(raw.replace(b"202412,",b"202501,"),meta))
refuse(lambda:A.rows_only(raw.replace(b"199307,",b"199308,"),meta))
refuse(lambda:A.rows_only(raw.replace(b"< 0 ,ZERO",b"WRONG,ZERO"),meta))
refuse(lambda:A.decimal_tick("-99.99"));refuse(lambda:A.decimal_tick(".001"))
s={"coverage_sha256":"1"*64,"rights":{"mock":True}};ctx=A.context(s);cs,ls=A.candidates(ctx);A.M.context(ctx)
ok(len(A.DEV)==len(A.OBS)==180 and len(cs)==7 and len(ctx["source"]["sleeves"])==8)
w=[c["body"]["development_targets"]["dictionary"][0] for c in cs];ok(w[0]==["1/7"]*7+["0/1"] and w[1]==["1/6"]*6+["0/1"]*2 and w[3]==["0/1"]*2+["1/4"]*4+["0/1"]*2)
ids=[c["id"] for c in cs];panel={"source_contract_sha256":A.digest(s),"raw_capture_sha256":A.RAW_SHA,"availability":"EXPOSED_HISTORICAL_FIRST_AVAILABILITY_UNKNOWN","months":A.DEV,"ticks":[[0]*8 for _ in A.DEV]}
p={"family":A.M.FAMILY,"role":"development","research_id":"FKD_NI_FIXED","context":ctx,"panel":panel,"candidates":cs,"arms":[{"name":"FULL_FIXED_COHORT","candidate_ids":ids}],"observation_policy":{"mode":"PREDECLARED_IDS_NOT_OUTCOME_SELECTION","ids":ids,"reference_ids":[]}}
A.M.validate_dev(p);m=A.catalog(p,"1.4.1");ok(m["profiles"][0]["budget"]["unique_paths"]==7 and m["profiles"][0]["budget"]["economics_evaluations"]==14)
lock=A.M.lock_from_dev(p,[]);ok(len(lock["observation_ids"])==7 and lock["selection_evidence"]==[])
print(json.dumps({"new_interface_controls":n,"market_values_read":0,"worker_runs":0,"economic_scoring_runs":0}))
