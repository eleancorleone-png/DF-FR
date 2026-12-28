"""Independent bounded row arithmetic; imports neither NumPy nor calculation."""
import math
from fractions import Fraction
from .contract import canonical
from .research_result_contract import check_row,fields,need,close,mean,WORLDS,ARMS,ROW_FIELDS,METRICS

TOP=("status","seed","replicas_per_world","arm_row_fields","replicas","world_arm_means","resource_counters",
     "scientific_result","financial_inference","joint_scientific_criterion","real_market_data","real_orders","esa_granted","no_frozen_oos_read")
def validate_result(profile,r):
    try:
        fields(r,TOP);need(len(canonical(r))<=131072)
        n=profile["parameters"]["replicas_per_world"];seed=profile["seed"]
        need(type(r["seed"]) is int and r["seed"]==seed and type(r["replicas_per_world"]) is int and r["replicas_per_world"]==n)
        need(r["status"]=="SCOPED_SYNTHETIC_SCALE_PRIOR_ENGINEERING_CHECK" and r["arm_row_fields"]==ROW_FIELDS)
        need(r["scientific_result"] is False and r["financial_inference"] is False and r["joint_scientific_criterion"]=="NOT_EVALUATED_ENGINEERING_ONLY")
        need(r["real_market_data"] is False and type(r["real_orders"]) is int and r["real_orders"]==0
             and r["esa_granted"] is False and r["no_frozen_oos_read"] is True)
        expected={"candidate_scoring_calls":3*n*3*12,"dev_rows_scored_candidates":3*n*3*12*256,
          "heldout_selected_forecast_rows":3*n*3*256,"unique_generated_dev_test_rows":3*n*2*256,"priority_keys_per_replica":64}
        need(canonical(r["resource_counters"])==canonical(expected))
        rows=r["replicas"];need(type(rows) is list and len(rows)==3*n)
        fields(r["world_arm_means"],WORLDS)
        for wi,world in enumerate(WORLDS):
            checked=[check_row(rows[wi*n+i],world,i) for i in range(n)]
            group=r["world_arm_means"][world];fields(group,ARMS)
            for arm in ARMS:
                fields(group[arm],METRICS)
                for metric in METRICS:close(group[arm][metric],mean([x[arm][metric] for x in checked]))
        return True
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,RecursionError):return False
