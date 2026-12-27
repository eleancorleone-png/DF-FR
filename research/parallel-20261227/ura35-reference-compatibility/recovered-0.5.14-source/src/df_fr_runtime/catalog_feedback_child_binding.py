"""Fixed child admission/readback dependency check in the existing task transaction."""
from . import catalog_feedback_child_protocol as C
from .contract import canonical

def verify_parent(db,spec):
    from . import task_store,worker
    from .feedback_continuation import validate_and_export
    def need(ok):
        if not ok:raise task_store.TaskError("MATURE_FEEDBACK_PARENT_MISMATCH")
    p=spec.captured_profile()
    need(p["family"]==C.FAMILY and canonical(p["parameters"])==canonical(C.PARAMETERS))
    parent_key=C.PARAMETERS["parent"]["task_key"]
    need(task_store.task_key(spec)!=parent_key)
    try:
        parent,state,receipt=task_store._load(db,parent_key)
        claim=worker._claim(db,parent_key)
        x=validate_and_export(parent,state,receipt,claim)
    except (ValueError,KeyError,TypeError) as ex:
        raise task_store.TaskError("MATURE_FEEDBACK_PARENT_NOT_VERIFIED") from ex
    s=x["state"];r=receipt["result"]
    props={v["arm"]:v for v in r["steps"][4]["proposals"]}
    pending={v["arm"]:v for v in s["unobserved_status_records"] if v["origin_step"]==4}
    actual={"parent":x["parent"],"state_fingerprint_sha256":x["state_fingerprint_sha256"],
      "source_logical_cutoff":s["source_logical_cutoff"],"child_logical_step":6,"maturing_origin":4,
      "prior_by_arm":{a:s["last_prior_by_arm"][a]["prior"] for a in ("knowledge","neutral")},
      "parent_proposals":{a:{"ids":props[a]["ids"],"proposal_sha256":props[a]["proposal_sha256"],
                            "pending_status_sha256":pending[a]["feedback_sha256"]} for a in props},
      "previously_applied_evidence":s["applied_evidence"],
      "remaining_unobserved":[v for v in s["unobserved_status_records"] if v["origin_step"]!=4]}
    need(canonical(actual)==canonical(p["parameters"]))
