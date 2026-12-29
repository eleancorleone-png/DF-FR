import argparse,difflib,hashlib,json,os,shutil
from pathlib import Path
p=argparse.ArgumentParser()
for k in ('base','fixture','out'):p.add_argument('--'+k,type=Path,required=True)
a=p.parse_args();os.umask(0o077)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,h):b=p.read_bytes();assert sha(b)==h;return b
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
oldmap=json.loads(read(a.base/'source-map.json','a8f1a0e3635fb510cf63f24d77cc63510fd03b42049d7ee55f24b845933afb01'))['new']
assert all(sha((a.base/'candidate'/n).read_bytes())==h for n,h in oldmap.items())
design=read(a.fixture/'design.json','34554367f9b2d2ad1deabd2ffb82803e3238d43efec4b25128d3783ebaa0045b')
orig=read(a.fixture/'contract_fixture.py','5573bbaf68699783cb0e09628adf97e44536d4e70d88cc3582f4ec8516a24f51').decode()
lock=json.loads(read(a.fixture/'pre_eval_lock.json','6dd7742265f52497aefe3cfd2b073681a1d501b6939e41c057a6ef6fea445f27'))
receipt=json.loads(read(a.fixture/'receipt.json','4a3af26069f23ae47531a58b13a702d172036f4047e8f927aaa4cbb458604d7f'))
assert sha(canon(lock))=='2a8848ee57324cece102e29e62bf4602a4d6e7bb683a00f39a53cab0dae7ee4c'
assert sha(canon(receipt))=='0ff0b28520b7fabb94e02ab303559e721bc77ceb31f2aa415f72f905158460f8'
o=a.out;o.mkdir(mode=0o700,exist_ok=False); dest=o/'candidate';shutil.copytree(a.base/'candidate',dest)
root=dest/'src/df_fr_runtime'
body=orig[orig.index('def h(x):'):orig.index('with (ROOT/"receipt.json").open("x")')]
old='with (ROOT/"pre_eval_lock.json").open("x") as f:json.dump(lock,f,sort_keys=True,indent=2);f.write("\\n")\nlock_digest=sha((ROOT/"pre_eval_lock.json").read_bytes())'
assert body.count(old)==1
body=body.replace(old,'lock_digest=sha((json.dumps(lock,sort_keys=True,indent=2)+"\\n").encode())\nassert lock_digest==LOCK_FILE_SHA')
# Original causal order preserved: lock before evaluation assignment; actual pure field calculation retained.
assert body.index('lock_digest=')<body.index('evaluation=[')
header='''"""Fixed synthetic cultivation fixture replay; engineering only.
Original standalone artifact preserved; primary kernel body is unchanged apart
from replacing file write/read of the pre-evaluation lock with in-memory seal.
The existing Worker owns all durable admission, fencing and commit.
"""
import hashlib,json,math
from pathlib import Path
from dataclasses import dataclass
from fractions import Fraction as Q
from .contract import canonical,digest,_fields
from .research_experiment import ExperimentSpec,ResearchExperimentError
from .faber_kernel import step
DESIGN_HASH="34554367f9b2d2ad1deabd2ffb82803e3238d43efec4b25128d3783ebaa0045b"
ORIGINAL_SOURCE_SHA="5573bbaf68699783cb0e09628adf97e44536d4e70d88cc3582f4ec8516a24f51"
LOCK_FILE_SHA="6dd7742265f52497aefe3cfd2b073681a1d501b6939e41c057a6ef6fea445f27"
LOCK_CANON_SHA="2a8848ee57324cece102e29e62bf4602a4d6e7bb683a00f39a53cab0dae7ee4c"
RESULT_CANON_SHA="0ff0b28520b7fabb94e02ab303559e721bc77ceb31f2aa415f72f905158460f8"
KERNEL_SHA="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697"
SCHEMA="df-fr/fixed-synthetic-cultivation-replay/v0.1"
SCOPE="SYNTHETIC_CULTIVATION_ENGINEERING_REPLAY_ONLY"
EXPERIMENT="KET_CULTIVATION_FIXTURE_REPLAY"
ADAPTER="fixed_synthetic_cultivation_replay_v1"
RUN_ID="cultivation-fixture-replay-001"
SEED_VERSION="NO_RANDOMNESS_V1"
BUDGET_VERSION="CULTIVATION_FIXTURE_REPLAY_BUDGET_V1"
BUDGET={"dev_periods":12,"eval_periods":12,"dev_effective_candidates_per_arm":4,"dev_unique_candidates":6,"evaluation_slots_per_arm":3,"evaluation_unique_candidates":3,"fee_bp":[0,25,50],"primary_fee_bp":25}
'''
footer='''
def pin():
    p=Path(__file__).with_name("faber_kernel.py")
    need(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==KERNEL_SHA,"CULTIVATION_KERNEL_PIN")
    need(sha(DESIGN_BYTES)==DESIGN_HASH,"CULTIVATION_DESIGN_PIN")
def need(ok,msg):
    if not ok:raise ResearchExperimentError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def module_sha():return sha(Path(__file__).read_bytes())
def obj():
    pin()
    return {"schema":SCHEMA,"experiment_id":EXPERIMENT,"run_id":RUN_ID,"branch":"B","scope":SCOPE,"adapter":ADAPTER,
      "protocol_sha256":DESIGN_HASH,"implementation_sha256":module_sha(),"seed":0,"seed_version":SEED_VERSION,"budget_version":BUDGET_VERSION,"budget_sha256":digest(BUDGET)}
@dataclass(frozen=True)
class CultivationReplaySpec(ExperimentSpec):
    @property
    def market_id(self):return "SYNTHETIC.CULTIVATION_FIXTURE_REPLAY_ONLY"
    def plan(self):
        return {**super().plan(),"schema":"df-fr/fixed-synthetic-cultivation-replay-plan/v0.1","scope":SCOPE,"adapter":ADAPTER,
          "design_sha256":DESIGN_HASH,"original_fixture_source_sha256":ORIGINAL_SOURCE_SHA,"kernel_sha256":KERNEL_SHA,
          "decision_eligible":False,"formal_acceptance":"NOT_ESTABLISHED"}
def parse_obj(o):
    need(type(o) is dict and canonical(o)==canonical(obj()),"CULTIVATION_FIXED_SPEC")
    return CultivationReplaySpec(EXPERIMENT,RUN_ID,"B",DESIGN_HASH,module_sha(),0,SEED_VERSION,BUDGET_VERSION,digest(BUDGET),digest(o))
def capture(protocol,implementation,seed,seed_version,budget_version,budget_sha):
    o=obj()
    need((protocol,implementation,seed,seed_version,budget_version,budget_sha)==(DESIGN_HASH,module_sha(),0,SEED_VERSION,BUDGET_VERSION,digest(BUDGET)),"CULTIVATION_PIN_MISMATCH")
    parse_obj(o);return canonical(o)
def verified_result(r):
    try:
        return (type(r) is dict and set(r)=={"status","fixture_result","pre_evaluation_lock"} and
          r["status"]=="SCOPED_OLD_SYNTHETIC_FIXTURE_REPLAY_ONLY" and
          digest(r["fixture_result"])==RESULT_CANON_SHA and digest(r["pre_evaluation_lock"])==LOCK_CANON_SHA and
          r["fixture_result"]["pre_eval_lock_sha256"]==LOCK_FILE_SHA)
    except (TypeError,ValueError,KeyError):return False
def wrap(spec,result):
    return {"status":"COMPLETED_FIXED_CULTIVATION_ENGINEERING_REPLAY",**spec.plan(),"result":result,"result_sha256":digest(result)}
def verified_receipt(spec,receipt):
    try:
        return (type(spec) is CultivationReplaySpec and spec==parse_obj(obj()) and verified_result(receipt["result"]) and
          canonical(receipt)==canonical(wrap(spec,receipt["result"])))
    except (TypeError,ValueError,KeyError,OSError):return False
def run(spec):
    need(type(spec) is CultivationReplaySpec and spec==parse_obj(obj()),"CULTIVATION_SPEC")
    r=calculate()
    need(verified_result(r),"CULTIVATION_PREVIOUS_EXACT_RESULT_PIN")
    return wrap(spec,r)
'''
indent=''.join('    '+x+'\n' for x in body.splitlines())
new=header+'DESIGN_BYTES='+repr(design)+'\ndef calculate():\n    pin()\n    design=json.loads(DESIGN_BYTES)\n'+indent+'    return {"status":"SCOPED_OLD_SYNTHETIC_FIXTURE_REPLAY_ONLY","fixture_result":receipt,"pre_evaluation_lock":lock}\n'+footer
(root/'cultivation_replay.py').write_text(new)
modulehash=sha((root/'cultivation_replay.py').read_bytes())
def replace(name,old,new):
    p=root/name;s=p.read_text();assert s.count(old)==1,(name,old,s.count(old));p.write_text(s.replace(old,new))
replace('contract.py',"    if type(obj) is dict and obj.get('schema')=='df-fr/synthetic-portfolio-target-expression/v0.1':", """    if type(obj) is dict and obj.get('schema')=='df-fr/fixed-synthetic-cultivation-replay/v0.1':
        from .research_experiment import _verify_fixed_added_family
        _verify_fixed_added_family('cultivation_replay.py')
        from .cultivation_replay import parse_obj
        return parse_obj(obj)
    if type(obj) is dict and obj.get('schema')=='df-fr/synthetic-portfolio-target-expression/v0.1':""")
replace('research_experiment.py','    protocol=checked_hash(protocol_sha256)\n    o={"schema":SCHEMA,', '''    if experiment_id=="KET_CULTIVATION_FIXTURE_REPLAY":
        _verify_fixed_added_family("cultivation_replay.py")
        from .cultivation_replay import capture
        return capture(protocol_sha256,implementation_sha256,seed,seed_version,budget_version,budget_sha256)
    protocol=checked_hash(protocol_sha256)
    o={"schema":SCHEMA,''')
replace('research_experiment.py','_FIXED_ADDED_FAMILIES = {','_FIXED_ADDED_FAMILIES = {"cultivation_replay.py":"'+modulehash+'",\n                         ')
replace('research_experiment.py','def run(spec):\n    if type(spec).__module__', '''def run(spec):
    if type(spec).__module__==__package__+".cultivation_replay":
        _verify_fixed_added_family("cultivation_replay.py")
        from .cultivation_replay import CultivationReplaySpec,run as run_cultivation
        need(type(spec) is CultivationReplaySpec,"ADDED_FAMILY_SPEC")
        return run_cultivation(spec)
    if type(spec).__module__''')
replace('research_experiment.py','def verified_receipt(spec,receipt):\n    if type(spec).__module__', '''def verified_receipt(spec,receipt):
    if type(spec).__module__==__package__+".cultivation_replay":
        try:
            _verify_fixed_added_family("cultivation_replay.py")
            from .cultivation_replay import CultivationReplaySpec,verified_receipt as verify_cultivation
            return type(spec) is CultivationReplaySpec and verify_cultivation(spec,receipt)
        except (ValueError,OSError):return False
    if type(spec).__module__''')
replace('research_projection.py','def kind(spec):\n', '''def kind(spec):
    from .cultivation_replay import CultivationReplaySpec,SCOPE as CULTIVATION_SCOPE
    if type(spec) is CultivationReplaySpec:return CULTIVATION_SCOPE
''')
# summary has generic pending return; insert after r assignment below exact existing line
q=root/'research_projection.py';s=q.read_text();anchor='    r=receipt["result"]\n';print([l for l in s.splitlines() if 'receipt[' in l and 'result' in l][:8])
assert s.count(anchor)==1
replace('research_projection.py',anchor,anchor+'''    from .cultivation_replay import CultivationReplaySpec
    if type(spec) is CultivationReplaySpec:
        f=r["fixture_result"]
        return {"status":r["status"],**take(f,("development_unique_evaluations","development_effective_budget_per_arm","evaluation_unique_evaluations","parent_net_dev_negative","parent_research_retained","economic_kernel_oracle_field_checks","independent_financial_evidence","formal_qualification")),
                "pre_eval_lock_sha256":f["pre_eval_lock_sha256"],"old_fixture_exact_match":True,"new_financial_evidence":False}
''')
replace('projection.py','        feedback_child_tasks=db.execute', '''        cultivation_tasks=db.execute("SELECT COUNT(*) FROM tasks WHERE json_extract(CAST(payload AS TEXT),'$.schema')='df-fr/fixed-synthetic-cultivation-replay/v0.1'").fetchone()[0]\n        cultivation_receipts=db.execute("SELECT COUNT(*) FROM receipts WHERE json_extract(CAST(result AS TEXT),'$.scope')='SYNTHETIC_CULTIVATION_ENGINEERING_REPLAY_ONLY'").fetchone()[0]\n        feedback_child_tasks=db.execute''')
replace('projection.py','    if probe_tasks:', '''    if cultivation_tasks:\n        scope += "_PLUS_SYNTHETIC_CULTIVATION_ENGINEERING_REPLAY"\n        domains["overview"][0]["value"]="SYNTHETIC_CULTIVATION_ENGINEERING_REPLAY_ONLY"\n        domains["research"].append(row("fixed-cultivation-replay-receipts","固定合成培养工程复现凭证",cultivation_receipts,"tasks","项"))\n    if probe_tasks:''')
replace('projection.py','+typed_tasks+typed_batch_tasks\n','+typed_tasks+typed_batch_tasks+cultivation_tasks\n')
replace('projection.py','source_bound_tasks,typed_tasks,typed_batch_tasks))>1:', 'source_bound_tasks,typed_tasks,typed_batch_tasks,cultivation_tasks))>1:')
replace('batch_worker.py','def dependency(spec):\n', '''def dependency(spec):
    if type(spec).__module__==__package__+".cultivation_replay":
        try:
            from .research_experiment import _verify_fixed_added_family
            _verify_fixed_added_family("cultivation_replay.py")
            from .cultivation_replay import CultivationReplaySpec,pin
            pin()
            if type(spec) is CultivationReplaySpec:return None
        except (ValueError,OSError):return "FIXED_RESEARCH_FAMILY_PIN_MISMATCH"
''')
previous='0.5.14.post3+ura170.1.ebr05.faber1.ket01.sourcebound2.pair1.readside1'
version=previous+'.cultivation1'
replace('__init__.py',previous,version)
p=dest/'pyproject.toml';s=p.read_text();assert s.count(previous)==1;p.write_text(s.replace(previous,version))
newmap={str(p.relative_to(dest)):sha(p.read_bytes()) for p in sorted(dest.rglob('*')) if p.is_file()}
changed=sorted(n for n in newmap if oldmap.get(n)!=newmap[n])
assert set(changed)=={'pyproject.toml','src/df_fr_runtime/__init__.py','src/df_fr_runtime/contract.py','src/df_fr_runtime/research_projection.py','src/df_fr_runtime/research_experiment.py','src/df_fr_runtime/cultivation_replay.py','src/df_fr_runtime/projection.py','src/df_fr_runtime/batch_worker.py'}
assert all(oldmap[n]==sha((a.base/'candidate'/n).read_bytes()) for n in oldmap)
patch=''
for n in changed:
 old=(a.base/'candidate'/n).read_text().splitlines(True) if n in oldmap else []
 new=(dest/n).read_text().splitlines(True)
 patch+=''.join(difflib.unified_diff(old,new,fromfile='a/'+n,tofile='b/'+n))
(o/'candidate.patch').write_text(patch)
(o/'source-map.json').write_bytes(canon({'base':oldmap,'new':newmap,'changed':changed}))
print(json.dumps({'module_sha256':modulehash,'map_sha256':sha((o/'source-map.json').read_bytes()),'patch_sha256':sha((o/'candidate.patch').read_bytes()),'changed':changed,'files':len(newmap)}))
