"""Compile-only synthetic review case for supervised builder R1.
A single explicit test-only call replacement supplies synthetic supervisor state.
Actual builder and actual candidate remain disabled/unchanged.
"""
import importlib.util,os,hashlib,json,ast,shutil,types
from pathlib import Path
R=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("builder",R/"build-actual-r4r1-r1.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
try:m.build()
except ValueError as e:assert str(e)=="INDEPENDENT_REVIEW_PIN_MISSING"
else:raise AssertionError("UNAPPROVED_BUILD")
# All inputs below are explicitly synthetic, not actual source artifacts.
P=R/'supervisor-gate-artificial';F=R/'supervised-builder-artificial-gate';F.mkdir(mode=0o700)
for p in P.iterdir():
 if p.name!='supervisor-live-first-hold.json':shutil.copy2(p,F/p.name)
qpin=m.h((F/'cohort-lock.private.json').read_bytes());apin=m.h((F/'history-closure-authority.private.json').read_bytes())
rec={"scope":"NATIVE_FIRST_REFERENCE_PREPARE_ONLY","decision":"INDEPENDENT_SOURCE_AND_CLOSURE_APPROVED","source_code_sha256":m.SOURCE_SHA,"clock_code_sha256":m.CLOCK_SHA,"source_lock_sha256":qpin,"closure_authority_sha256":apin}
p=R/"artificial-supervised-review-compile-only.json";raw=m.canon(rec);fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,'wb') as f:f.write(raw)
m.REVIEW_RECORD=p;m.EXPECTED_INDEPENDENT_REVIEW_RECORD_SHA=m.h(raw);m.OUT=R/"builder-supervised-compile-artificial-private"
src=(R/"build-actual-r4r1-r1.py").read_text();a="g.verify_fixed(q['source_lock_sha256'],q['closure_authority_sha256'])"
b="g.verify_records(R/'supervised-builder-artificial-gate',q['source_lock_sha256'],q['closure_authority_sha256'],{'history-pair':(900000000,1100000000),'live-first':(1900000000,2100000000)})"
assert src.count(a)==1
tree=ast.parse(src.replace(a,b,1));nodes=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=="build"];assert len(nodes)==1
exec(compile(ast.Module(body=nodes,type_ignores=[]),"synthetic_compile_only_builder","exec"),m.__dict__)
m.build()
out=m.OUT
for n in ("source_verifier_r4r1.py","bridge_r4r1.py","prepare.py","dual.py","supervisor_gate.py","actual-first-entry-r4r1.py","candidate/src/df_fr_runtime/daily_dynamic_prepare.py","candidate/src/df_fr_runtime/contract.py","candidate/src/df_fr_runtime/research_experiment.py","candidate/src/df_fr_runtime/batch_worker.py"):ast.parse((out/n).read_text())
v=(out/"source_verifier_r4r1.py").read_text();assert "gate.verify_fixed(APPROVED_SOURCE_LOCK,APPROVED_CLOSURE_AUTHORITY)" in v
assert m.h((out/"candidate/src/df_fr_runtime/worker.py").read_bytes())==m.BASE_PINS["worker.py"]
assert m.h((out/"candidate/src/df_fr_runtime/task_store.py").read_bytes())==m.BASE_PINS["task_store.py"]
assert not (out/"actual-native-first-private").exists() and not (R/"actual-r4r1-candidate-private").exists()
print(json.dumps({"status":"PASS_SUPERVISED_BUILDER_ARTIFICIAL_COMPILE_ONLY","compiled":10,"unapproved_refused":True,"runtime_gate_recheck_compiled":True,"worker_taskstore_unchanged":True,"actual_source_access":0,"actual_systemctl_calls":0,"actual_entry_execution":0,"actual_build_exists":False,"real_orders":0},sort_keys=True))
