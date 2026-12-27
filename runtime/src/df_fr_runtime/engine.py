"""Pure synthetic W0 adapter, shared by direct and persistent W1 entry paths."""
from .contract import RunSpec, digest

def run_fixture(spec: RunSpec):
    values = [row.value for row in spec.rows]
    result = {"fixture_count":len(values),"fixture_sum":sum(values),
              "fixture_min":min(values),"fixture_max":max(values)}
    return {"status":"COMPLETED_SYNTHETIC_FIXTURE", **spec.plan(),
            "result":result,"result_sha256":digest(result)}
