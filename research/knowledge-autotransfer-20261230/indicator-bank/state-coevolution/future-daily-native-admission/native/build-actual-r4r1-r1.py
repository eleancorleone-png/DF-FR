"""Disabled build template for independently authorized actual first-live R4r1.
No CLI args, caller pin, network, data transfer or deployment. Must be separately reviewed
after actual source closure and a local independent review record is available.
"""
from pathlib import Path
import hashlib,os,stat,json,shutil
R=Path(__file__).resolve().parent
# This is intentionally absent. A future reviewed derivative may pin the exact record locally;
# never populate it from a self-hash of the candidate/source or an untrusted caller.
EXPECTED_INDEPENDENT_REVIEW_RECORD_SHA=None
REVIEW_RECORD=R/'native-independent-review.private.json'
OUT=R/'actual-r4r1-candidate-private'
BASE=Path('/home/northstarlab/df-fr-mature-daily-prototypes-20261229-private/candidate')
PINS={"source_verifier_r4r1.py":"c2d73b6e12c9cc974be3890c1b861ff4399b9ec9c57498b889e9d175419989f8","bridge_r4r1.py":"bad09e0447fa28c391c39f4f3ef68678f0a461063a17cc600e4cab87d5e138cf","wrapper-template-r4r1.py":"96a24c8697ca58a3bc55405c5766b54be7656d7abafb1867c4e1ae4d60d3770b","actual-first-entry-r4r1.py":"5a9fc9feb560ead97fe1b52fc2114b61b7adbf4489de24329b74d7d57c2132e7","prepare.py":"0fee2ab517e6a3e291b48e6366dff11d09ef6d4382d87d890b8b64e66212b819","dual.py":"40d0a55d2622bd14a9b95e7ef754240bf9b2da679180fcf497f592d1a9397218","supervisor_gate.py":"513c0cbf7479f8a42b0c596642cf2d2eae4e4407d7a2e4b97b3eddc2dd9ba78f"}
SOURCE_SHA="e5ba7fa3fe5051dcd871d719ffd66f2978e378d6e7a6eb81fb0cf4ecee27896e"
CLOCK_SHA="f4f5ebe8c26f2102b19102a05d3bb2dfceb29c12113b5b70be0ec6a8d72b32c0"
BASE_PINS={"contract.py":"21e6af48dc7ae18e98ccf9c79fab1fd99c8a72784bdd87b289d4bfd2413fd775","research_experiment.py":"1507de74bcc781ae50e3b0fa8590fa8dbf22ec1026affc4e6a9dce3fea8c8c7c","batch_worker.py":"2caa3db1ca8e8f7fbc62355d12217dbef8c9123e08d200ed326287cc0c1dbada","task_store.py":"6916be43f49d820a0f87678ae2670efea171112af98d276c3073426b3c2f08e5","worker.py":"79b930324f16d6f0660e42e2d3660f4a204023552a25620a6a82389def85cd35"}
CP=Path('/home/northstarlab/df-fr-online-durable-20261230-private/checkpoint.py')
CP_SHA='26d085eaedaa6a9202b52cd12b85eaa805d21e4c0aaf5580a387a5003c34aac5'
def need(v,e):
 if not v:raise ValueError(e)
def h(raw):return hashlib.sha256(raw).hexdigest()
def canon(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def checked(p,pin):
 need(p.is_file() and not p.is_symlink() and h(p.read_bytes())==pin,"BUILD_SOURCE_PIN");return p.read_text()
def once(s,a,b):
 need(s.count(a)==1,"BUILD_ANCHOR");return s.replace(a,b,1)
def edit(path,pairs):
 s=path.read_text()
 for a,b in pairs:s=once(s,a,b)
 path.write_text(s)
def build():
 # No actual file access before a separately sealed independent approval, and no arbitrary path.
 need(isinstance(EXPECTED_INDEPENDENT_REVIEW_RECORD_SHA,str),"INDEPENDENT_REVIEW_PIN_MISSING")
 st=REVIEW_RECORD.lstat();need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid() and st.st_nlink==1,"INDEPENDENT_REVIEW_FILE_ROLE")
 raw=REVIEW_RECORD.read_bytes();need(h(raw)==EXPECTED_INDEPENDENT_REVIEW_RECORD_SHA,"INDEPENDENT_REVIEW_RECORD_PIN")
 q=json.loads(raw);need(canon(q)==raw and set(q)=={"scope","decision","source_code_sha256","clock_code_sha256","source_lock_sha256","closure_authority_sha256"} and q["scope"]=="NATIVE_FIRST_REFERENCE_PREPARE_ONLY" and q["decision"]=="INDEPENDENT_SOURCE_AND_CLOSURE_APPROVED" and q["source_code_sha256"]==SOURCE_SHA and q["clock_code_sha256"]==CLOCK_SHA,"INDEPENDENT_REVIEW_BIND")
 import re
 need(all(type(q[k]) is str and re.fullmatch("[0-9a-f]{64}",q[k]) for k in ("source_lock_sha256","closure_authority_sha256")),"INDEPENDENT_REVIEW_FIELD")
 need(not OUT.exists(),"BUILD_ALREADY_EXISTS")
 sources={n:checked(R/n,x) for n,x in PINS.items()}
 import types
 g=types.ModuleType('fixed_supervisor_gate');exec(compile(sources['supervisor_gate.py'],'fixed_supervisor_gate','exec'),g.__dict__)
 g.verify_fixed(q['source_lock_sha256'],q['closure_authority_sha256'])
 for n,x in BASE_PINS.items():checked(BASE/'src/df_fr_runtime'/n,x)
 checked(CP,CP_SHA)
 os.umask(0o077);OUT.mkdir(mode=0o700);shutil.copytree(BASE,OUT/'candidate')
 # Compile independently reviewed actual authority pins exclusively inside new private build.
 v=sources["source_verifier_r4r1.py"]
 v=once(v,"APPROVED_SOURCE_LOCK=None","APPROVED_SOURCE_LOCK="+repr(q["source_lock_sha256"]))
 v=once(v,"APPROVED_CLOSURE_AUTHORITY=None","APPROVED_CLOSURE_AUTHORITY="+repr(q["closure_authority_sha256"]))
 v=once(v,' path=SOURCE_DIR/',' gatepath=Path(__file__).resolve().parent/"supervisor_gate.py";gate_raw=gatepath.read_bytes()\n need(h(gate_raw)=="513c0cbf7479f8a42b0c596642cf2d2eae4e4407d7a2e4b97b3eddc2dd9ba78f","SUPERVISOR_GATE_PIN")\n gate=types.ModuleType("sealed_supervisor_gate");exec(compile(gate_raw,str(gatepath),"exec"),gate.__dict__);gate.verify_fixed(APPROVED_SOURCE_LOCK,APPROVED_CLOSURE_AUTHORITY)\n path=SOURCE_DIR/')
 (OUT/'source_verifier_r4r1.py').write_text(v)
 for n in ("prepare.py","dual.py","supervisor_gate.py"): (OUT/n).write_text(sources[n])
 bridge=once(sources["bridge_r4r1.py"],"sys.path.insert(0,str(OLD));import checkpoint as cp","if hashlib.sha256((OLD/'checkpoint.py').read_bytes()).hexdigest()!="+repr(CP_SHA)+":raise ValueError('CHECKPOINT_REUSE_PIN')\nsys.path.insert(0,str(OLD));import checkpoint as cp\nif Path(cp.__file__).resolve()!=(OLD/'checkpoint.py').resolve():raise ValueError('CHECKPOINT_REUSE_LOCATION')")
 (OUT/'bridge_r4r1.py').write_text(bridge)
 entry=once(sources["actual-first-entry-r4r1.py"],repr(str(R)).replace("'",'"'),repr(str(OUT)).replace("'",'"'))
 # Exact root string is present once; no deployment/start.
 (OUT/'actual-first-entry-r4r1.py').write_text(entry)
 codepins={n:h((OUT/n).read_bytes()) for n in ("source_verifier_r4r1.py","prepare.py","dual.py","bridge_r4r1.py","supervisor_gate.py")}
 w=once(sources["wrapper-template-r4r1.py"],repr(str(R)),repr(str(OUT)))
 w=once(w,"SOURCE_CODE_PINS",repr(codepins))
 P=OUT/'candidate/src/df_fr_runtime';W=P/'daily_dynamic_prepare.py';W.write_text(w)
 anchor="    if type(obj) is dict and obj.get('schema')=='df-fr/synthetic-virtual-match-fixture-spec/v0.1':\n"
 edit(P/'contract.py',[(anchor,"    if type(obj) is dict and obj.get('schema')=='df-fr/native-dynamic-daily-prepare/v0.1':\n        from .research_experiment import _verify_fixed_added_family\n        _verify_fixed_added_family('daily_dynamic_prepare.py')\n        from .daily_dynamic_prepare import parse_obj\n        return parse_obj(obj)\n"+anchor)])
 edit(P/'research_experiment.py',[('_FIXED_ADDED_FAMILIES = {','_FIXED_ADDED_FAMILIES = {"daily_dynamic_prepare.py":"'+h(W.read_bytes())+'",'),('def run(spec):\n','def run(spec):\n    if type(spec).__module__==__package__+".daily_dynamic_prepare":\n        _verify_fixed_added_family("daily_dynamic_prepare.py")\n        from .daily_dynamic_prepare import run as run_prepare\n        return run_prepare(spec)\n'),('def verified_receipt(spec,receipt):\n','def verified_receipt(spec,receipt):\n    if type(spec).__module__==__package__+".daily_dynamic_prepare":\n        _verify_fixed_added_family("daily_dynamic_prepare.py")\n        from .daily_dynamic_prepare import verified_receipt as verify_prepare\n        return verify_prepare(spec,receipt)\n')])
 edit(P/'batch_worker.py',[('def dependency(spec):\n','def dependency(spec):\n    if type(spec).__module__==__package__+".daily_dynamic_prepare":\n        try:\n            from .research_experiment import _verify_fixed_added_family\n            _verify_fixed_added_family("daily_dynamic_prepare.py")\n            from .daily_dynamic_prepare import pin\n            pin(); return None\n        except (ValueError,OSError):return "FIXED_RESEARCH_FAMILY_PIN_MISMATCH"\n')])
 # Read-only verification of the resulting code and source map is required before actual entry.
 # Do not print codepins (the verifier code digest encodes private authority) or source metadata.
 print("ACTUAL_CANDIDATE_BUILD_ONLY_REVIEW_REQUIRED")
if __name__=="__main__":
 try:build()
 except Exception:print("HOLD_ACTUAL_BUILD_NO_RETRY");raise SystemExit(1) from None
