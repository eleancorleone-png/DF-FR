"""Single fixed, allowlisted synthetic research experiment admission boundary.

No script loader, caller source paths, network, venue or market/account input.
The only approved fixed source/protocol are hash-bound below. Receipt checking must never rerun
the complete research experiment.
"""
from dataclasses import dataclass
import json
import re
from hashlib import sha256
from pathlib import Path
from importlib.metadata import version,PackageNotFoundError
from .contract import canonical,digest,_fields,_id,_integer,ContractError

SCHEMA="df-fr/fixed-synthetic-research-experiment-spec/v0.1"
SCOPE="FIXED_SYNTHETIC_RESEARCH_EXPERIMENT_ONLY"
ADAPTER="fixed_synthetic_research_experiment_v1"
# Independently reviewed and explicitly approved fixed artifacts at 20786eebc7ad10c05a52df8bcb902c80c0a87726.
# A compiled allowlist, not a runtime option, environment switch or generic launcher.
RUN_ID="knowledge-prior-scale-001"
PROTOCOL_SHA="923f2bc5d0e509676d94e6879d5ecfda74a578ca34fcdda7904b5cf83bdb9026"
IMPLEMENTATION_SHA="6c8bd469cb9544a4fd945cefea964b4b0439a1c8523f35475db0f954f0c47b17"
BUDGET={"replicas_per_world":64,"worlds":["ALIGNED_SCALE_INVARIANT","MISMATCH_ABSOLUTE","NULL"],
        "arms":["uniform","knowledge","reversed"],"proposal_budget_each_arm":12,
        "dev_rows":256,"test_rows":256,"candidate_space":64,"candidate_scoring_calls":6912}
BUDGET_SHA="c0e90801356482388d30edb110635386bf85f9a1f0d98f01abe9c043f2f6e89e"
APPROVED={"schema":SCHEMA,"experiment_id":"KNOWLEDGE_PRIOR_SCALE","run_id":RUN_ID,
          "branch":"B","scope":SCOPE,"adapter":ADAPTER,"protocol_sha256":PROTOCOL_SHA,
          "implementation_sha256":IMPLEMENTATION_SHA,"seed":2026122704,
          "seed_version":"numpy-seedsequence-v1","budget_version":"knowledge-prior-scale-budget-v1",
          "budget_sha256":BUDGET_SHA}
class ResearchExperimentError(ValueError):pass

def need(ok,reason):
    if not ok:raise ResearchExperimentError(reason)
def checked_hash(x):
    need(type(x) is str and re.fullmatch("[a-f0-9]{64}",x) is not None,"RESEARCH_HASH_FORMAT")
    return x

@dataclass(frozen=True)
class ExperimentSpec:
    experiment_id:str
    run_id:str
    branch:str
    protocol_sha256:str
    implementation_sha256:str
    seed:int
    seed_version:str
    budget_version:str
    budget_sha256:str
    spec_sha256:str
    @property
    def source_sha256(self):return self.protocol_sha256
    @property
    def market_id(self):return "SYNTHETIC.RESEARCH_ONLY"
    def plan(self):
        return {"schema":"df-fr/fixed-synthetic-research-experiment-plan/v0.1",
          "experiment_id":self.experiment_id,"run_id":self.run_id,"branch":self.branch,
          "spec_sha256":self.spec_sha256,"source_sha256":self.protocol_sha256,
          "protocol_sha256":self.protocol_sha256,"implementation_sha256":self.implementation_sha256,
          "seed":self.seed,"seed_version":self.seed_version,"budget_version":self.budget_version,"budget_sha256":self.budget_sha256,
          "scope":SCOPE,"adapter":ADAPTER,"market_id":self.market_id,
          "qualification":"NOT_EVALUATED","esa_granted":False,"real_execution_authorized":False,
          "real_orders":0,"new_market_requests":0,"historical_data_access":False}

def parse_obj(o):
    _fields(o,("schema","experiment_id","run_id","branch","scope","adapter","protocol_sha256",
               "implementation_sha256","seed","seed_version","budget_version","budget_sha256"),"RESEARCH_EXPERIMENT_FIELDS")
    if o["schema"]!=SCHEMA or o["branch"]!="B" or o["scope"]!=SCOPE or o["adapter"]!=ADAPTER:
        raise ContractError("RESEARCH_EXPERIMENT_SCOPE")
    experiment_id=_id(o["experiment_id"],"INVALID_EXPERIMENT_ID")
    protocol=checked_hash(o["protocol_sha256"]);implementation=checked_hash(o["implementation_sha256"]);budget=checked_hash(o["budget_sha256"])
    seed=_integer(o["seed"],0,2**64-1,"INVALID_RESEARCH_SEED")
    seed_version=_id(o["seed_version"],"INVALID_SEED_VERSION");budget_version=_id(o["budget_version"],"INVALID_BUDGET_VERSION")
    run_id=_id(o["run_id"],"INVALID_RUN_ID")
    need(run_id==RUN_ID,"FIXED_RESEARCH_RUN_ID")
    need(APPROVED is not None,"RESEARCH_EXPERIMENT_NOT_APPROVED")
    need(o==APPROVED,"FIXED_RESEARCH_PROTOCOL_NOT_APPROVED")
    return ExperimentSpec(experiment_id,run_id,"B",protocol,implementation,seed,seed_version,budget_version,budget,digest(o))

def freeze(experiment_id,protocol_sha256,implementation_sha256,seed,seed_version,budget_version,budget_sha256):
    protocol=checked_hash(protocol_sha256)
    o={"schema":SCHEMA,"experiment_id":experiment_id,"run_id":RUN_ID,
       "branch":"B","scope":SCOPE,"adapter":ADAPTER,"protocol_sha256":protocol,
       "implementation_sha256":implementation_sha256,"seed":seed,"seed_version":seed_version,
       "budget_version":budget_version,"budget_sha256":budget_sha256}
    spec=parse_obj(o)
    verify_fixed_artifacts(spec)
    return canonical(o)

def wrap(spec,result):
    return {"status":"COMPLETED_FIXED_SYNTHETIC_RESEARCH_EXPERIMENT",**spec.plan(),
            "result":result,"result_sha256":digest(result)}

def verify_fixed_artifacts(spec):
    need(spec==parse_obj(APPROVED),"FIXED_RESEARCH_SPEC_MISMATCH")
    root=Path(__file__).resolve().parent
    for filename,pin in (("knowledge_scale_prior.py",IMPLEMENTATION_SHA),("knowledge_scale_prior_freeze.json",PROTOCOL_SHA)):
        with (root/filename).open("rb") as f:
            raw=f.read(65537)
        need(len(raw)<=65536 and sha256(raw).hexdigest()==pin,"FIXED_RESEARCH_ARTIFACT_PIN")
    need(digest(BUDGET)==BUDGET_SHA,"FIXED_RESEARCH_BUDGET_PIN")

def run(spec):
    from .research_catalog import CatalogSpec,run as run_catalog
    if isinstance(spec,CatalogSpec):return run_catalog(spec)
    verify_fixed_artifacts(spec)
    try:actual=version("numpy")
    except PackageNotFoundError:raise ResearchExperimentError("NUMPY_NOT_INSTALLED") from None
    need(actual=="2.3.5","NUMPY_PIN")
    # The only fixed module import on this path. Neither read nor replay imports it.
    from . import knowledge_scale_prior
    result=knowledge_scale_prior.run_experiment()
    verify_fixed_artifacts(spec)
    from .research_result_contract import validate_result
    need(validate_result(result),"RESEARCH_RESULT_CONTRACT")
    return wrap(spec,result)

def verified_receipt(spec,receipt):
    # Independent bounded arithmetic validation, NOT an execution or DGP rerun.
    from .research_catalog import CatalogSpec,verified_receipt as verify_catalog
    if isinstance(spec,CatalogSpec):return verify_catalog(spec,receipt)
    try:
        verify_fixed_artifacts(spec)
        from .research_result_contract import validate_result
        result=receipt["result"]
        return validate_result(result) and canonical(receipt)==canonical(wrap(spec,result))
    except (ValueError,TypeError,KeyError,OSError,RecursionError,OverflowError):
        return False
