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

# Additional sealed, previously executed research-only families. No generic loader.
_FIXED_ADDED_FAMILIES = {"active_probe.py":"8c05ed318a75ef2403652b38c4bfc501982d57a58c9f9358c202b7aefe71473e",
                         "reference_donor.py":"e701d55de4d156b988e508c57ae6cbd3be17867ea03fa1048c0f81c6766445b4",
                         "ebr05_fixed.py":"830a957d9e554e866d224788c2ce1893b24baf1c1c5eab6b7d9cc87eb3f3351d",
                         "faber_fixed.py":"880ff301b7981d4e92426984fa983077497d140dd2bceaca57f489b529c96c53",
                         "portfolio_target.py":"f573168fa07d6c84f3dc3c7fc857510a81f295677744cab98d3ff7a83c0f3c71",
                         "f01_transfer.py":"6f2754d89df44fb6c93a7a4787dc2cb0196b66182a9ab8a9de4c9939f93efa97"}

def _verify_fixed_added_family(filename):
    need(filename in _FIXED_ADDED_FAMILIES,"ADDED_FAMILY_NOT_ALLOWED")
    p=Path(__file__).resolve().parent/filename
    need(p.is_file() and not p.is_symlink(),"ADDED_FAMILY_FILE")
    with p.open("rb") as f:raw=f.read(65537)
    need(len(raw)<=65536 and sha256(raw).hexdigest()==_FIXED_ADDED_FAMILIES[filename],"ADDED_FAMILY_PIN")

def run(spec):
    if type(spec).__module__==__package__+".f01_transfer":
        _verify_fixed_added_family("f01_transfer.py")
        from .f01_transfer import F01Spec,run as run_f01
        need(type(spec) is F01Spec,"ADDED_FAMILY_SPEC")
        return run_f01(spec)
    if type(spec).__module__==__package__+".portfolio_target":
        _verify_fixed_added_family("portfolio_target.py")
        from .portfolio_target import PortfolioSpec,run as run_portfolio
        need(type(spec) is PortfolioSpec,"ADDED_FAMILY_SPEC")
        return run_portfolio(spec)
    if type(spec).__module__==__package__+".faber_fixed":
        _verify_fixed_added_family("faber_fixed.py")
        from .faber_fixed import FaberSpec,run as run_faber
        need(type(spec) is FaberSpec,"ADDED_FAMILY_SPEC")
        return run_faber(spec)
    if type(spec).__module__==__package__+".ebr05_fixed":
        _verify_fixed_added_family("ebr05_fixed.py")
        from .ebr05_fixed import Ebr05Spec,run as run_ebr05
        need(type(spec) is Ebr05Spec,"ADDED_FAMILY_SPEC")
        return run_ebr05(spec)
    if type(spec).__module__==__package__+".active_probe":
        _verify_fixed_added_family("active_probe.py")
        from .active_probe import ProbeSpec,run as run_probe
        need(type(spec) is ProbeSpec,"ADDED_FAMILY_SPEC")
        return run_probe(spec)
    if type(spec).__module__==__package__+".reference_donor":
        _verify_fixed_added_family("reference_donor.py")
        from .reference_donor import DonorSpec,run as run_donor
        need(type(spec) is DonorSpec,"ADDED_FAMILY_SPEC")
        return run_donor(spec)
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
    if type(spec).__module__==__package__+".f01_transfer":
        try:
            _verify_fixed_added_family("f01_transfer.py")
            from .f01_transfer import F01Spec,verified_receipt as verify_f01
            return type(spec) is F01Spec and verify_f01(spec,receipt)
        except (ValueError,OSError):return False
    if type(spec).__module__==__package__+".portfolio_target":
        try:
            _verify_fixed_added_family("portfolio_target.py")
            from .portfolio_target import PortfolioSpec,verified_receipt as verify_portfolio
            return type(spec) is PortfolioSpec and verify_portfolio(spec,receipt)
        except (ValueError,OSError):return False
    if type(spec).__module__==__package__+".faber_fixed":
        try:
            _verify_fixed_added_family("faber_fixed.py")
            from .faber_fixed import FaberSpec,verified_receipt as verify_faber
            return type(spec) is FaberSpec and verify_faber(spec,receipt)
        except (ValueError,OSError):return False
    if type(spec).__module__==__package__+".ebr05_fixed":
        try:
            _verify_fixed_added_family("ebr05_fixed.py")
            from .ebr05_fixed import Ebr05Spec,verified_receipt as verify_ebr05
            return type(spec) is Ebr05Spec and verify_ebr05(spec,receipt)
        except (ValueError,OSError):return False
    if type(spec).__module__==__package__+".active_probe":
        try:
            _verify_fixed_added_family("active_probe.py")
            from .active_probe import ProbeSpec,verified_receipt as verify_probe
            return type(spec) is ProbeSpec and verify_probe(spec,receipt)
        except (ValueError,OSError):return False
    if type(spec).__module__==__package__+".reference_donor":
        try:
            _verify_fixed_added_family("reference_donor.py")
            from .reference_donor import DonorSpec,verified_receipt as verify_donor
            return type(spec) is DonorSpec and verify_donor(spec,receipt)
        except (ValueError,OSError):return False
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
