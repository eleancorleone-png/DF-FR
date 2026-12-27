"""Pure synthetic W0 adapter, shared by direct and persistent W1 entry paths."""
from .contract import RunSpec, digest

def run_fixture(spec: RunSpec):
    values = [row.value for row in spec.rows]
    result = {"fixture_count":len(values),"fixture_sum":sum(values),
              "fixture_min":min(values),"fixture_max":max(values)}
    return {"status":"COMPLETED_SYNTHETIC_FIXTURE", **spec.plan(),
            "result":result,"result_sha256":digest(result)}


def expected_fixture_receipt(spec: RunSpec):
    """Independent bounded integer-loop oracle; no call to the adapter."""
    total=0;count=0;lo=hi=spec.rows[0].value
    for row in spec.rows:
        value=row.value;total+=value;count+=1
        if value<lo:lo=value
        if value>hi:hi=value
    summary={'fixture_count':count,'fixture_sum':total,'fixture_min':lo,'fixture_max':hi}
    return {'status':'COMPLETED_SYNTHETIC_FIXTURE',**spec.plan(),'result':summary,'result_sha256':digest(summary)}


def run_adapter(spec):
    from .typed_rank_batch_contract import BatchRankSpec,run as run_batch_rank
    if isinstance(spec,BatchRankSpec):return run_batch_rank(spec)
    from .typed_rank_contract import TypedRankSpec,run as run_typed_rank
    if isinstance(spec,TypedRankSpec):return run_typed_rank(spec)
    from .research_experiment import ExperimentSpec,run as run_research_experiment
    if isinstance(spec,ExperimentSpec):return run_research_experiment(spec)
    from .research_evidence import EvidenceSpec,run as run_research_check
    if isinstance(spec,EvidenceSpec):return run_research_check(spec)
    from .fast_contract import FastSpec,wrap as wrap_fast
    if isinstance(spec,FastSpec):
        from .fast_proxy import run
        return wrap_fast(spec,run())
    from .virtual_contract import VirtualSpec,wrap as wrap_virtual
    if isinstance(spec,VirtualSpec):
        from .virtual_control import execute_case
        data=spec.inputs();result,_=execute_case(data['case'],data['rows'])
        return wrap_virtual(spec,result)
    from .native_contract import NativeSpec,wrap
    if isinstance(spec,NativeSpec):
        from .native_observe import observe_view
        return wrap(spec,observe_view(spec.view()))
    return run_fixture(spec)


def expected_receipt(spec):
    from .research_evidence import EvidenceSpec,expected as expected_research_check
    if isinstance(spec,EvidenceSpec):return expected_research_check(spec)
    from .native_contract import NativeSpec,expected_native_result,wrap
    if isinstance(spec,NativeSpec):return wrap(spec,expected_native_result(spec))
    return expected_fixture_receipt(spec)


def receipt_matches(spec,receipt):
    from .typed_rank_batch_contract import BatchRankSpec,verified_receipt as verify_batch_rank
    if isinstance(spec,BatchRankSpec):return verify_batch_rank(spec,receipt)
    from .typed_rank_contract import TypedRankSpec,verified_receipt as verify_typed_rank
    if isinstance(spec,TypedRankSpec):return verify_typed_rank(spec,receipt)
    from .research_experiment import ExperimentSpec,verified_receipt as verify_experiment
    if isinstance(spec,ExperimentSpec):return verify_experiment(spec,receipt)
    from .fast_contract import FastSpec,verified_receipt as verify_fast
    if isinstance(spec,FastSpec):return verify_fast(spec,receipt)
    from .virtual_contract import VirtualSpec,verified_receipt
    if isinstance(spec,VirtualSpec):return verified_receipt(spec,receipt)
    from .contract import canonical
    return canonical(receipt)==canonical(expected_receipt(spec))
