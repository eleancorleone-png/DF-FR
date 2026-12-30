import hashlib,shutil
from pathlib import Path
R=Path(__file__).resolve().parent; P=R/'candidate/src/df_fr_runtime'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
S=R/'wrapper-template.py'
wrapper=S.read_text().replace('ORACLE_PIN',h(R/'checkpoint-oracles.json')).replace('CHECKPOINT_PIN',h(R/'checkpoint.py'))
Q=P/'online_fixture';Q.mkdir(exist_ok=False);(Q/'__init__.py').write_text('')
import checkpoint
for n in list(checkpoint.FILES)+['checkpoint.py','checkpoint-oracles.json']:shutil.copy2(R/n,Q/n)
W=P/'online_checkpoint.py';W.write_text(wrapper)
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
def edit(name,pairs):
 p=P/name;s=p.read_text()
 for a,b in pairs:s=once(s,a,b)
 p.write_text(s)
# Fixed current dailyproto1 source pins checked before modification.
base={'contract.py':'21e6af48dc7ae18e98ccf9c79fab1fd99c8a72784bdd87b289d4bfd2413fd775','task_store.py':'6916be43f49d820a0f87678ae2670efea171112af98d276c3073426b3c2f08e5','research_experiment.py':'1507de74bcc781ae50e3b0fa8590fa8dbf22ec1026affc4e6a9dce3fea8c8c7c','worker.py':'79b930324f16d6f0660e42e2d3660f4a204023552a25620a6a82389def85cd35','batch_worker.py':'2caa3db1ca8e8f7fbc62355d12217dbef8c9123e08d200ed326287cc0c1dbada'}
assert all(h(P/n)==v for n,v in base.items())
anchor="    if type(obj) is dict and obj.get('schema')=='df-fr/synthetic-virtual-match-fixture-spec/v0.1':\n";edit('contract.py',[(anchor,"    if type(obj) is dict and obj.get('schema')=='df-fr/fixed-online-checkpoint/v0.1':\n        from .research_experiment import _verify_fixed_added_family\n        _verify_fixed_added_family('online_checkpoint.py')\n        from .online_checkpoint import parse_obj\n        return parse_obj(obj)\n"+anchor)])
edit('research_experiment.py',[('_FIXED_ADDED_FAMILIES = {','_FIXED_ADDED_FAMILIES = {"online_checkpoint.py":"'+h(W)+'",'),('def run(spec):\n','def run(spec):\n    if type(spec).__module__==__package__+".online_checkpoint":\n        raise ResearchExperimentError("CHECKPOINT_WORKER_PARENT_REQUIRED")\n'),('def verified_receipt(spec,receipt):\n','def verified_receipt(spec,receipt):\n    if type(spec).__module__==__package__+".online_checkpoint":\n        _verify_fixed_added_family("online_checkpoint.py")\n        from .online_checkpoint import verified_receipt as verify_checkpoint\n        return verify_checkpoint(spec,receipt)\n')])
edit('batch_worker.py',[('def dependency(spec):\n','def dependency(spec):\n    if type(spec).__module__==__package__+".online_checkpoint":\n        try:\n            from .research_experiment import _verify_fixed_added_family\n            _verify_fixed_added_family("online_checkpoint.py")\n            from .online_checkpoint import pin\n            pin(); return None\n        except (ValueError,OSError):return "FIXED_RESEARCH_FAMILY_PIN_MISMATCH"\n')])
a='    from .typed_rank_contract import TypedRankSpec,verify_parent as verify_typed_parent\n'
b='        from .typed_rank_contract import TypedRankSpec,verify_parent as verify_typed_parent\n'
# Exact anchors differ only indent; replace with full preceding distinctive line.
edit('task_store.py',[('        raise TaskError(\'STORED_SPEC_MISMATCH\')\n'+a,'        raise TaskError(\'STORED_SPEC_MISMATCH\')\n    from .online_checkpoint import CheckpointSpec,parent as checkpoint_parent\n    if type(spec) is CheckpointSpec:checkpoint_parent(db,spec)\n'+a),("        db.execute('BEGIN IMMEDIATE')\n"+b,"        db.execute('BEGIN IMMEDIATE')\n        from .online_checkpoint import CheckpointSpec,parent as checkpoint_parent\n        if type(spec) is CheckpointSpec:checkpoint_parent(db,spec)\n"+b)])
edit('worker.py',[("        if state!='PENDING' or r!=(generation,worker,'CLAIMED'):raise WorkerError('CLAIM_NOT_CURRENT')\n    return run_adapter(spec)","        if state!='PENDING' or r!=(generation,worker,'CLAIMED'):raise WorkerError('CLAIM_NOT_CURRENT')\n        from .online_checkpoint import CheckpointSpec,parent as checkpoint_parent,compute as checkpoint_compute\n        is_checkpoint=type(spec) is CheckpointSpec\n        prior=checkpoint_parent(db,spec) if is_checkpoint else None\n    return checkpoint_compute(spec,prior) if is_checkpoint else run_adapter(spec)")])
import json
(R/'source-map.json').write_text(json.dumps({'base':base,'modified':{n:h(P/n) for n in base},'wrapper':h(W),'checkpoint':h(Q/'checkpoint.py'),'oracles':h(Q/'checkpoint-oracles.json')},sort_keys=True))
print('PATCHED_FIXED_CHECKPOINT_FAMILY')
