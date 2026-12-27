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
