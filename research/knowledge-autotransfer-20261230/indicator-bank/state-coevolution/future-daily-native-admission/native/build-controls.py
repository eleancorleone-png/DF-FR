"""Compile-only artificial review record; never reads actual prelock or closure."""
import importlib.util,os,hashlib,json,ast
from pathlib import Path
R=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("builder",R/"build-actual-r4r1.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
try:m.build()
except ValueError as e:assert str(e)=="INDEPENDENT_REVIEW_PIN_MISSING"
else:raise AssertionError("UNAPPROVED_BUILD")
rec={"scope":"NATIVE_FIRST_REFERENCE_PREPARE_ONLY","decision":"INDEPENDENT_SOURCE_AND_CLOSURE_APPROVED","source_code_sha256":m.SOURCE_SHA,"clock_code_sha256":m.CLOCK_SHA,"source_lock_sha256":"a"*64,"closure_authority_sha256":"b"*64}
p=R/"artificial-independent-review-compile-only.json";raw=m.canon(rec);fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,'wb') as f:f.write(raw)
m.REVIEW_RECORD=p;m.EXPECTED_INDEPENDENT_REVIEW_RECORD_SHA=m.h(raw);m.OUT=R/"builder-compile-artificial-private";m.build()
out=m.OUT
for n in ("source_verifier_r4r1.py","bridge_r4r1.py","prepare.py","dual.py","actual-first-entry-r4r1.py","candidate/src/df_fr_runtime/daily_dynamic_prepare.py","candidate/src/df_fr_runtime/contract.py","candidate/src/df_fr_runtime/research_experiment.py","candidate/src/df_fr_runtime/batch_worker.py"):ast.parse((out/n).read_text())
assert m.h((out/"candidate/src/df_fr_runtime/worker.py").read_bytes())==m.BASE_PINS["worker.py"]
assert m.h((out/"candidate/src/df_fr_runtime/task_store.py").read_bytes())==m.BASE_PINS["task_store.py"]
assert not (out/"actual-native-first-private").exists()
assert not (R/"actual-r4r1-candidate-private").exists()
print(json.dumps({"status":"PASS_ACTUAL_BUILDER_ARTIFICIAL_COMPILE_ONLY","compiled":9,"unapproved_refused":True,"worker_taskstore_unchanged":True,"actual_source_access":0,"actual_entry_execution":0,"actual_build_exists":False,"real_orders":0},sort_keys=True))
