import io,json,zipfile,importlib.util
from pathlib import Path
p=Path(__file__).with_name("epu-adapter.py");spec=importlib.util.spec_from_file_location("epuadapter",p);A=importlib.util.module_from_spec(spec);spec.loader.exec_module(A)
n=0
def ok(v):
 global n
 assert v;n+=1
def refuse(fn):
 try:fn()
 except ValueError:return ok(True)
 raise AssertionError("not refused")
# Exact column permutation; non-required month values remain uninterpreted.
raw=io.BytesIO()
rows=["Average Value Weighted Returns -- Monthly",","+",".join(A.FF_NAMES)]
for m in A.T.months(192607,201912):
 rows.append(str(m)+","+(",".join(str(j) for j in range(10)) if m==199201 else ",".join(["INVALID"]*10)))
with zipfile.ZipFile(raw,"w") as z:z.writestr("mock.csv","\n".join(rows))
ok(A.panel_values(raw.getvalue(),[199201])==[[0,700,800,100,200,600,0]])
refuse(lambda:A.panel_values(raw.getvalue(),[200201]))
# All equal index => all low, reverse and static paths coincide economically; preserve all six structural IDs.
ts=A.T.compile_fixed({"schema":A.T.SCHEMA,"series":A.T.SERIES,"raw_sha256":"1"*64,"review_sha256":"2"*64,"rows":[[m,"100"] for m in A.T.INPUT]},"1"*64,"2"*64)
s={"epu_raw_sha256":"1"*64,"epu_review_sha256":"2"*64,"epu_normalized_sha256":ts["normalized_sha256"],"target_sha256":A.digest(ts),"protocol_sha256":A.PROTOCOL_SHA,"compiler_sha256":A.COMPILER_SHA,"return_source_sha256":A.FF_SHA,"return_prior_commit":A.FF_RECEIPT,"rights":{"mock":True},"return_unit":A.M.RETURN_UNIT}
ctx=A.contract(s,ts); ok(ctx["development_months"]==A.T.DEV and ctx["observation_months"]==A.T.OBS and ctx["source"]["sleeves"]==A.T.SLEEVES)
panel={"source_contract_sha256":A.digest(s),"raw_capture_sha256":A.FF_SHA,"availability":"EXPOSED_HISTORICAL_FIRST_AVAILABILITY_UNKNOWN","months":A.T.DEV,"ticks":[[0]*7 for _ in A.T.DEV]}
p=A.T.build_development(ctx,panel,ts,s["target_sha256"],A.PROTOCOL_SHA,A.digest(ctx));m=A.catalog(p,"1.3.1")
ok(m["profiles"][0]["budget"]["candidates"]==6 and m["profiles"][0]["budget"]["unique_paths"]==4 and m["profiles"][0]["budget"]["economics_evaluations"]==8)
lock=A.M.lock_from_dev(p,[]);ok(len(lock["observation_ids"])==6 and lock["selection_evidence"]==[])
refuse(lambda:A.contract({**s,"target_sha256":"0"*64},ts));refuse(lambda:A.contract({**s,"return_source_sha256":"0"*64},ts))
print(json.dumps({"new_interface_controls":n,"market_values_read":0,"worker_runs":0,"economic_scoring_runs":0,"formal_qualification":"NOT_EVALUATED"}))
