"""Sanitized reproducible read-side method: not the exact executed command.
Pass six exact pinned public files in order; no embedded archive or raw rows.
"""
from pathlib import Path
import sys
def read_arg(i):return Path(sys.argv[i]).read_bytes().decode('utf-8')
import re,hashlib
src=read_arg(1)
p3=read_arg(2)
p4=read_arg(3)
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def apply_one(text,patch):
    p=patch.splitlines(keepends=True);i=next(i for i,x in enumerate(p) if x=="--- a/src/df_fr_runtime/research_projection.py\n")+2
    orig=text.splitlines(keepends=True);out=[];at=0
    while i<len(p) and p[i].startswith("@@"):
        start=int(re.match(r"@@ -(\d+)",p[i]).group(1))-1
        out+=orig[at:start];at=start;i+=1
        while i<len(p) and p[i][:1] in (" ","+","-") and not p[i].startswith("--- a/"):
            tag,body=p[i][0],p[i][1:]
            if tag in (" ","-"):
                assert orig[at]==body,(at,repr(orig[at]),repr(body))
                at+=1
            if tag in (" ","+"):out.append(body)
            i+=1
    return "".join(out+orig[at:])
print("base",sha(src));s3=apply_one(src,p3);print("post3",sha(s3));s4=apply_one(s3,p4);print("post4",sha(s4))
import ast,base64,gzip,json,types
assert sha(s4)=="c669ce5a41eb514e4d2be1153c1fa77e7cbcf3b1fcd6dba6cd685969a38ddc3d"
orig=ast.parse(s4)
f=[x for x in orig.body if isinstance(x,ast.FunctionDef) and x.name=="typed_prepare_funnel"]
assert len(f)==1
scope={}
exec(compile(ast.Module(body=f,type_ignores=[]),"exact_post4_funnel.py","exec"),scope)
encoded=Path(sys.argv[4]).read_bytes()
assert hashlib.sha256(encoded).hexdigest()=="53b14bde7be79d9b73383fc0fa2cba0e77bf945055be738b70f18a29bb9cdd31"
raw=gzip.decompress(base64.b64decode(encoded))
assert hashlib.sha256(raw).hexdigest()=="50377a4fe725e51aeb60c4ada48d29d848dbeaa0e4b74ec8ff7531e00387f8a0"
receipt=json.loads(raw)["receipt"];r=receipt["result"]
def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
assert digest(receipt)=="276b6693c51dcb0af6f6b713ffd267b48ec75709bdc53b1dfc4681a4e1c321a0"
assert digest(r)=="f317c3adb8500488b45eebf7555076e78f35f9b9102d463bc7ce4dcf37b1110c"
assert receipt["role"]=="prepare"
funnel=scope["typed_prepare_funnel"](types.SimpleNamespace(role=receipt["role"],slot=None),r)
stored=json.loads(read_arg(5))['stored_readonly_funnel']
assert funnel==stored
candidate=read_arg(6)
assert sha(candidate)=="36c393d92d77053482fed08fe76463a487377bea7b8918f9ecd494ed99e6864a"
exec(compile(candidate,"ket05_candidate.py","exec"),scope)
before=digest(receipt)
a=scope["typed_label_coverage"](funnel,r)
assert before==digest(receipt)
assert a["selected_test_paths"]==2 and a["calibration_paths"]==1
assert a["eligible_scope"]["coverage"]=="COMPLETE" and a["scored_scope"]["coverage"]=="PARTIAL"
assert a["economic_opportunity"]=="UNKNOWN"
print(json.dumps({"status":"PASS_SCOPED_ARCHIVED_PREPARE_PARENT_READ_SIDE","source_post4_sha256":sha(s4),"original_projection_exact":True,"receipt_sha256":before,"candidate_sha256":sha(candidate),"derived_coverage":a,"old_summary_case_count":len(r["panel"]),"full_summary_imported":False,"actual_native_execution":0,"new_research_scores":0,"real_market_data":False,"old_receipt_mutated":False},sort_keys=True))
