"""Bounded independent synthetic task dispatch, not a new scheduler/service.
Reuses the one durable task/claim/receipt store. No auto takeover/heartbeat,
market access, external effects or model calls. Adapter versions must be present.
"""
from importlib.metadata import version,PackageNotFoundError
import re
from .contract import ContractError,_integer,_id
from .task_store import _open,_load,TaskError
from . import worker
from .native_contract import NativeSpec
from .virtual_contract import VirtualSpec
from .fast_contract import FastSpec
from .research_evidence import EvidenceSpec
from .research_experiment import ExperimentSpec
from .research_catalog import CatalogSpec,FAMILY as CATALOG_FIXTURE_FAMILY,MINI_FAMILY
from .catalog_feedback_protocol import FAMILY as FEEDBACK_FAMILY
from .catalog_feedback_child_protocol import FAMILY as FEEDBACK_CHILD_FAMILY

class BatchError(ValueError):pass

def dependency(spec):
    if type(spec).__module__==__package__+".f01_transfer":
        try:
            from .research_experiment import _verify_fixed_added_family
            _verify_fixed_added_family("f01_transfer.py")
            from .f01_transfer import F01Spec,pin
            pin()
            if type(spec) is F01Spec:return None
        except (ValueError,OSError):return "FIXED_RESEARCH_FAMILY_PIN_MISMATCH"
    if type(spec).__module__==__package__+".portfolio_target":
        try:
            from .research_experiment import _verify_fixed_added_family
            _verify_fixed_added_family("portfolio_target.py")
            from .portfolio_target import PortfolioSpec,pin
            pin()
            if type(spec) is PortfolioSpec:return None
        except (ValueError,OSError):return "FIXED_RESEARCH_FAMILY_PIN_MISMATCH"
    if type(spec).__module__==__package__+".faber_fixed":
        try:
            from .research_experiment import _verify_fixed_added_family
            _verify_fixed_added_family("faber_fixed.py")
            from .faber_fixed import FaberSpec,verify_artifacts
            verify_artifacts()
            if type(spec) is FaberSpec:return None
        except (ValueError,OSError):return "FIXED_RESEARCH_FAMILY_PIN_MISMATCH"
    if type(spec).__module__==__package__+".ebr05_fixed":
        try:
            from .research_experiment import _verify_fixed_added_family
            _verify_fixed_added_family("ebr05_fixed.py")
            from .ebr05_fixed import Ebr05Spec,verify_artifacts
            verify_artifacts()
            if type(spec) is Ebr05Spec:return None
        except (ValueError,OSError):return "FIXED_RESEARCH_FAMILY_PIN_MISMATCH"
    if type(spec).__module__==__package__+".active_probe":
        try:
            from .research_experiment import _verify_fixed_added_family
            _verify_fixed_added_family("active_probe.py")
            from .active_probe import ProbeSpec
            if type(spec) is ProbeSpec:return None
        except (ValueError,OSError):return "FIXED_RESEARCH_FAMILY_PIN_MISMATCH"
    if type(spec).__module__==__package__+".reference_donor":
        try:
            from .research_experiment import _verify_fixed_added_family
            _verify_fixed_added_family("reference_donor.py")
            from .reference_donor import DonorSpec
            if type(spec) is DonorSpec:return None
        except (ValueError,OSError):return "FIXED_RESEARCH_FAMILY_PIN_MISMATCH"
    from .typed_rank_batch_contract import BatchRankSpec,dependency as batch_rank_dependency
    if isinstance(spec,BatchRankSpec):return batch_rank_dependency(spec)
    from .typed_rank_contract import TypedRankSpec,dependency as typed_dependency
    if isinstance(spec,TypedRankSpec):return typed_dependency(spec)
    if isinstance(spec,CatalogSpec) and spec.captured_profile()["family"]==CATALOG_FIXTURE_FAMILY:return None
    if isinstance(spec,(NativeSpec,VirtualSpec)):package,required='nautilus-trader','2.0.0rc11'
    elif isinstance(spec,(FastSpec,ExperimentSpec)):package,required='numpy','2.3.5'
    else:return None
    try:actual=version(package)
    except PackageNotFoundError:return f'{package}:NOT_INSTALLED'
    if actual!=required:return f'{package}:VERSION_MISMATCH'
    return None

def run(path,worker_id,max_tasks,after=None):
    _id(worker_id,'INVALID_WORKER_ID');_integer(max_tasks,1,32,'INVALID_BATCH_BUDGET')
    if after is not None and (type(after) is not str or re.fullmatch('[a-f0-9]{64}',after) is None):raise BatchError('INVALID_BATCH_CURSOR')
    with _open(path,'ro') as db:
        db.execute('BEGIN')
        if not worker._exists(db):raise BatchError('WORKER_NOT_INITIALIZED')
        # Only unclaimed or explicitly fenced PENDING tasks are eligible.
        # Avoid searching the entire history; deterministic bounded page.
        rows=db.execute("""SELECT t.task_key FROM tasks t LEFT JOIN fixture_worker_claims c ON t.task_key=c.task_key
                  WHERE t.state='PENDING' AND (c.task_key IS NULL OR c.claim_state='FENCED') AND t.task_key>? ORDER BY t.task_key LIMIT 65""",(after or '',)).fetchall()
    outcomes=[];attempted=0;last=None;research_seen=False;experiment_seen=False;catalog_seen=False;mini_seen=False;feedback_seen=False;other_seen=False
    for (key,) in rows[:64]:
        if attempted>=max_tasks:break
        last=key
        try:
            with _open(path,'ro') as db:
                db.execute('BEGIN');spec,state,_=_load(db,key)
            if isinstance(spec,EvidenceSpec):research_seen=True
            if isinstance(spec,CatalogSpec):
                if spec.captured_profile()["family"] in (FEEDBACK_FAMILY,FEEDBACK_CHILD_FAMILY):feedback_seen=True
                elif spec.captured_profile()["family"]==MINI_FAMILY:mini_seen=True
                else:catalog_seen=True
            elif isinstance(spec,ExperimentSpec):experiment_seen=True
            else:other_seen=True
            if state!='PENDING':outcomes.append({'task_key':key,'status':'NO_LONGER_PENDING'});continue
            blocker=dependency(spec)
            if blocker:outcomes.append({'task_key':key,'status':'BLOCKED_DEPENDENCY','reason':blocker});continue
            claimed=worker.claim(path,key,worker_id)
            if claimed['status']!='CLAIMED':outcomes.append({'task_key':key,'status':claimed['status']});continue
        except (TaskError,ContractError,worker.WorkerError) as exc:
            outcomes.append({'task_key':key,'status':'NOT_CLAIMED','reason':str(exc)});continue
        attempted+=1;generation=claimed['generation']
        try:
            result=worker.run_claimed(path,key,worker_id,generation)
            outcomes.append({'task_key':key,'status':result['status'],'generation':generation,'result_sha256':result['receipt']['result_sha256']})
        except Exception as exc:
            # Unknown or failed compute is not a success, and a claimed task is
            # never blindly reclaimed. Retain only structured type, not raw traceback.
            outcomes.append({'task_key':key,'status':'COMPUTE_OR_COMMIT_FAILED_REVIEW_CLAIM','generation':generation,'reason_type':type(exc).__name__})
    return {'status':'BOUNDED_RESEARCH_CATALOG_MATURE_FEEDBACK_DRAIN_COMPLETE' if feedback_seen and not (catalog_seen or mini_seen or experiment_seen or research_seen or other_seen) else 'BOUNDED_RESEARCH_CATALOG_SCALE_FAMILY_DRAIN_COMPLETE' if mini_seen and not (feedback_seen or catalog_seen or experiment_seen or research_seen or other_seen) else 'BOUNDED_RESEARCH_CATALOG_FIXTURE_DRAIN_COMPLETE' if catalog_seen and not (feedback_seen or mini_seen or experiment_seen or research_seen or other_seen) else 'BOUNDED_MIXED_RESEARCH_DRAIN_COMPLETE' if catalog_seen or mini_seen or feedback_seen else 'BOUNDED_RESEARCH_EXPERIMENT_DRAIN_COMPLETE' if experiment_seen else 'BOUNDED_RESEARCH_EVIDENCE_DRAIN_COMPLETE' if research_seen else 'BOUNDED_SYNTHETIC_DRAIN_COMPLETE','worker_id':worker_id,'max_tasks':max_tasks,'attempted':attempted,
            'scanned':len(outcomes),'additional_candidates_not_scanned':len(rows)>len(outcomes),'next_cursor':last if len(rows)>len(outcomes) else None,'outcomes':outcomes,'real_orders':0,'real_market_requests':0}
