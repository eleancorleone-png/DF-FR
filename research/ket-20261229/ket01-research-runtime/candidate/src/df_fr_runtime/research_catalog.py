"""Data-only finite catalog; no dynamic import, code loader or arbitrary input.

The reviewed operator-installed data wheel is the admission trust boundary.
A manifest digest detects changes, not author authenticity. Only explicitly finite internal engineering computation families are implemented;
no financial research or trading claim. New algorithm families still need separately reviewed code.
"""
from dataclasses import dataclass
from hashlib import sha256
from importlib.metadata import distribution,version,PackageNotFoundError
import json
from pathlib import Path,PurePosixPath
import re
from .contract import canonical,digest,_fields,_id,_integer,_pairs,ContractError
from .research_experiment import ExperimentSpec,ResearchExperimentError,checked_hash

DIST="df-fr-fixed-research-catalog"
DATA="df_fr_fixed_research_catalog/catalog.json"
CAT_SCHEMA="df-fr/fixed-research-catalog/v0.1"
SPEC_SCHEMA="df-fr/fixed-catalog-contract-fixture-spec/v0.1"
SCOPE="FIXED_DECLARATIVE_RESEARCH_CONTRACT_FIXTURE"
ADAPTER="fixed_declarative_catalog_fixture_v1"
FAMILY="builtin_integer_contract_probe_v1"
IMPLEMENTATION_SHA="cbc857e7f5e557e83aaaa210ae886eb007d63ce91b2e74d5fd9b7a6511c3265f"
CAT_SCHEMA_V2="df-fr/fixed-research-catalog/v0.2"
CAT_SCOPE_V2="FIXED_DECLARATIVE_RESEARCH_CATALOG_ONLY"
MINI_FAMILY="scale_prior_small_engineering_v1"
MINI_SCOPE="FIXED_DECLARATIVE_SCALE_PRIOR_ENGINEERING_CHECK"
MINI_SCHEMA="df-fr/fixed-catalog-scale-family-spec/v0.1"
MINI_ADAPTER="fixed_declarative_scale_family_v1"
MINI_PINS={"catalog_scale_family.py":"14817a00d74654ba8cd936a081b30d8bb10fe72693c7e0ef855ad5576bc1b047",
 "catalog_scale_family_contract.py":"f8d6de44bc03c381823bd8820ca30cb6ac672b737cdd44bec11027f58b0e00fa",
 "knowledge_scale_prior.py":"6c8bd469cb9544a4fd945cefea964b4b0439a1c8523f35475db0f954f0c47b17",
 "research_result_contract.py":"a4be81fee6b892bdf45ac3bba7f82d3d5af337186f5c0ebb9a445832b86f56a7"}
MINI_IMPLEMENTATION_SHA="87ab346f6401185a683943ca2b2035f32e9d7094ad8fde96b01f623252010040"
MINI_SEEDS={"SCALE_PRIOR_CHECK_01":2026122711,"SCALE_PRIOR_CHECK_02":2026122712,
            "SCALE_PRIOR_CHECK_03":2026122713,"SCALE_PRIOR_CHECK_04":2026122714}
from . import catalog_feedback_protocol as FB
FB_PINS={'catalog_feedback_protocol.py': '5e146ec841d7b3015c43840a5b21a712bfa9e04767af3e1343d888c47645dea7', 'catalog_feedback_contract.py': 'ad3791ab84461222f3bfea96e4783b51e2e29c25e4a8ff94c263d7e80916bc8b', 'catalog_feedback_family.py': 'ddc2212917956f2501bc58a37cfb427f297eb66257939fd70b459919c46114bd'}
FB_IMPLEMENTATION_SHA="da41cb07b43c455097c287340f3f5028f1579b2eba7cffaa31d7baa311c85287"
from . import catalog_feedback_child_protocol as FC
FC_PINS={'catalog_feedback_child_binding.py': '193c58861e12fee4531ecf66611b30a5063b9a11d91003d81c22475fd5e0e1c1', 'catalog_feedback_child_contract.py': 'ee8e0ad116113fa2dc8014113673bb8f767014969eb59ed26dde357bb51b3786', 'catalog_feedback_child_protocol.py': '0fb876b28530c0d6f08d39c496a5f5fa16df14ff691a98d10d1e94c1c04d720c', 'catalog_feedback_child_family.py': '8a48f067dae68c622e81f33037a374a8a61880f9d06b28baad8bc4e9351b9696', 'feedback_continuation.py': '6f8540a31cddafa049d56ee110671c826f920915919283d244ef1b8224952483', 'verify_panel_consistency.py': '2d20f639043fc431f2f1e8ee6e87a04c44cbe1bae68280500ffa60b38e21e236', 'catalog_feedback_protocol.py': '5e146ec841d7b3015c43840a5b21a712bfa9e04767af3e1343d888c47645dea7', 'catalog_feedback_family.py': 'ddc2212917956f2501bc58a37cfb427f297eb66257939fd70b459919c46114bd', 'catalog_feedback_contract.py': 'ad3791ab84461222f3bfea96e4783b51e2e29c25e4a8ff94c263d7e80916bc8b'}
FC_IMPLEMENTATION_SHA="c9f748c849b69125c489a8a49d684da9623b580503546eab0a3ca6587ca1ca49"
MAX_CATALOG_BYTES=16384
class ResearchCatalogError(ValueError):pass
def need(ok,reason):
    if not ok:raise ResearchCatalogError(reason)
def verify_family(family=FAMILY):
    root=Path(__file__).resolve().parent
    need(family in (FAMILY,MINI_FAMILY,FB.FAMILY,FC.FAMILY),"CATALOG_FAMILY_OR_SCOPE")
    if family==MINI_FAMILY:
        need(digest(MINI_PINS)==MINI_IMPLEMENTATION_SHA,"CATALOG_BUILTIN_IMPLEMENTATION_PIN")
        pins=MINI_PINS
    elif family==FB.FAMILY:
        need(digest(FB_PINS)==FB_IMPLEMENTATION_SHA,"CATALOG_BUILTIN_IMPLEMENTATION_PIN")
        pins=FB_PINS
    elif family==FC.FAMILY:
        need(digest(FC_PINS)==FC_IMPLEMENTATION_SHA,"CATALOG_BUILTIN_IMPLEMENTATION_PIN")
        pins=FC_PINS
    else:pins={"catalog_fixture_family.py":IMPLEMENTATION_SHA}
    for name,pin in pins.items():
        with (root/name).open("rb") as f:raw=f.read(65537)
        need(len(raw)<=65536 and sha256(raw).hexdigest()==pin,"CATALOG_BUILTIN_IMPLEMENTATION_PIN")

def profile(p):
    if type(p) is dict and p.get("family")==FC.FAMILY:
        _fields(p,("experiment_id","family","scope","seed","seed_version","budget_version","budget","parameters"),"CATALOG_PROFILE_FIELDS")
        need(p["experiment_id"]==FC.EXPERIMENT and p["scope"]==FC.SCOPE and type(p["seed"]) is int and p["seed"]==FC.SEED
             and p["seed_version"]=="FIXED_FEEDBACK_CHILD_SEED_V1" and p["budget_version"]=="FIXED_FEEDBACK_CHILD_BUDGET_V1","CATALOG_FEEDBACK_CHILD_PROFILE")
        need(canonical(p["parameters"])==canonical(FC.PARAMETERS),"CATALOG_FEEDBACK_CHILD_PARAMETERS")
        need(canonical(p["budget"])==canonical(FC.BUDGET),"CATALOG_BUDGET_MISMATCH")
        return p
    if type(p) is dict and p.get("family")==FB.FAMILY:
        _fields(p,("experiment_id","family","scope","seed","seed_version","budget_version","budget","parameters"),"CATALOG_PROFILE_FIELDS")
        need(p["experiment_id"]==FB.EXPERIMENT and p["scope"]==FB.SCOPE and type(p["seed"]) is int and p["seed"]==FB.SEED
             and p["seed_version"]=="FIXED_FEEDBACK_SEED_V1" and p["budget_version"]=="FIXED_MATURITY_BUDGET_V1","CATALOG_FEEDBACK_PROFILE")
        need(canonical(p["parameters"])==canonical({"source_protocol_sha256":digest(FB.SOURCE),"clock":"LOGICAL_SYNTHETIC_STEPS_ONLY"}),"CATALOG_FEEDBACK_PARAMETERS")
        need(canonical(p["budget"])==canonical(FB.BUDGET),"CATALOG_BUDGET_MISMATCH")
        return p
    if type(p) is dict and p.get("family")==MINI_FAMILY:
        _fields(p,("experiment_id","family","scope","seed","seed_version","budget_version","budget","parameters"),"CATALOG_PROFILE_FIELDS")
        ident=p["experiment_id"]
        need(type(ident) is str and ident in MINI_SEEDS and p["scope"]==MINI_SCOPE,"CATALOG_MINI_PROFILE_OR_SCOPE")
        need(type(p["seed"]) is int and p["seed"]==MINI_SEEDS[ident] and p["seed_version"]=="FIXED_SCALE_SEED_SLOTS_V1"
             and p["budget_version"]=="FIXED_SCALE_SMALL_BUDGET_V1","CATALOG_FIXED_PROFILE_VERSION")
        _fields(p["parameters"],("replicas_per_world",),"CATALOG_MINI_PARAMETERS")
        n=p["parameters"]["replicas_per_world"]
        need(type(n) is int and n in (2,4),"CATALOG_MINI_BUDGET")
        b={"world_count":3,"replicas_per_world":n,"arm_count":3,"proposal_budget_each_arm":12,
           "dev_rows":256,"test_rows":256,"candidate_space":64,"candidate_scoring_calls":3*n*3*12}
        need(canonical(p["budget"])==canonical(b),"CATALOG_BUDGET_MISMATCH")
        return p
    _fields(p,("experiment_id","family","scope","seed","seed_version","budget_version","budget","values"),"CATALOG_PROFILE_FIELDS")
    ident=p["experiment_id"];need(type(ident) is str and re.fullmatch(r"[A-Z][A-Z0-9_]{2,39}",ident) is not None,"CATALOG_PROFILE_ID")
    need(p["family"]==FAMILY and p["scope"]==SCOPE,"CATALOG_FAMILY_OR_SCOPE")
    need(type(p["seed"]) is int and p["seed"]==0 and p["seed_version"]=="NO_RANDOMNESS_V1"
         and p["budget_version"]=="INTEGER_CONTRACT_BOUND_V1","CATALOG_FIXED_PROFILE_VERSION")
    values=p["values"];need(type(values) is list and 1<=len(values)<=16 and all(type(x) is int and -1000000<=x<=1000000 for x in values),"CATALOG_VALUES_BOUNDS")
    need(canonical(p["budget"])==canonical({"max_values":16,"value_count":len(values),"search_attempts":0}),"CATALOG_BUDGET_MISMATCH")
    return p

def manifest(m):
    _fields(m,("schema","release","scope","profiles"),"CATALOG_FIELDS")
    need((m["schema"],m["scope"]) in ((CAT_SCHEMA,SCOPE),(CAT_SCHEMA_V2,CAT_SCOPE_V2)) and type(m["release"]) is str
         and re.fullmatch(r"[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}",m["release"]) is not None,"CATALOG_IDENTITY")
    rows=m["profiles"];need(type(rows) is list and 1<=len(rows)<=16,"CATALOG_PROFILE_COUNT")
    ids=[profile(p)["experiment_id"] for p in rows]
    if m["schema"]==CAT_SCHEMA:need(all(p["family"]==FAMILY for p in rows),"CATALOG_V1_FIXTURE_ONLY")
    need(ids==sorted(set(ids)),"CATALOG_PROFILE_ORDER_OR_DUPLICATE")
    need(len(canonical(m))<=MAX_CATALOG_BYTES,"CATALOG_TOO_LARGE")
    return m

def installed(expected_pin):
    checked_hash(expected_pin)
    try:d=distribution(DIST)
    except PackageNotFoundError:raise ResearchCatalogError("CATALOG_DATA_NOT_INSTALLED") from None
    files=list(d.files or ())
    paths=[str(x) for x in files]
    need(len(paths)==len(set(paths)) and DATA in paths,"CATALOG_DISTRIBUTION_FILES")
    for n in paths:
        p=PurePosixPath(n)
        need(not p.is_absolute() and ".." not in p.parts,"CATALOG_DISTRIBUTION_FILES")
        # No executable source, compiled code, pth or entry point inside the data wheel.
        need(n==DATA or (len(p.parts)==2 and p.parts[0]==f"df_fr_fixed_research_catalog-{d.version}.dist-info"
                        and p.parts[1] in {"METADATA","WHEEL","RECORD","INSTALLER","REQUESTED","direct_url.json","top_level.txt"}),
             "CATALOG_DISTRIBUTION_NOT_DATA_ONLY")
    base=Path(d.locate_file("")).resolve();target=Path(d.locate_file(DATA))
    need(target.resolve()==base/DATA and target.is_file(),"CATALOG_DATA_PATH")
    with target.open("rb") as f:raw=f.read(MAX_CATALOG_BYTES+1)
    need(len(raw)<=MAX_CATALOG_BYTES and sha256(raw).hexdigest()==expected_pin,"CATALOG_INSTALLED_PIN_MISMATCH")
    try:m=manifest(json.loads(raw,object_pairs_hook=_pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError("NONFINITE"))))
    except (UnicodeError,ValueError,TypeError,RecursionError) as exc:
        if isinstance(exc,(ResearchCatalogError,ContractError)):raise
        raise ResearchCatalogError("CATALOG_INVALID_JSON") from None
    need(raw==canonical(m) and m["release"]==d.version,"CATALOG_VERSION_OR_CANONICAL_MISMATCH")
    for family in sorted({p["family"] for p in m["profiles"]}):verify_family(family)
    return m

@dataclass(frozen=True)
class CatalogSpec(ExperimentSpec):
    catalog_sha256:str
    catalog_release:str
    profile_sha256:str
    manifest_bytes:bytes
    @property
    def market_id(self):
        if self.captured_profile()["family"]==FC.FAMILY:return "SYNTHETIC.MATURE_FEEDBACK_CHILD_ENGINEERING_ONLY"
        if self.captured_profile()["family"]==FB.FAMILY:return "SYNTHETIC.MATURE_FEEDBACK_ENGINEERING_ONLY"
        return "SYNTHETIC.SCALE_PRIOR_ENGINEERING_ONLY" if self.captured_profile()["family"]==MINI_FAMILY else "SYNTHETIC.ENGINEERING_CONTRACT_FIXTURE"
    def captured_profile(self):
        m=manifest(json.loads(self.manifest_bytes))
        return find(m,self.experiment_id)
    def plan(self):
        out=super().plan()
        if self.captured_profile()["family"]==FC.FAMILY:
            return {**out,"schema":"df-fr/fixed-catalog-mature-feedback-child-plan/v0.1","scope":FC.SCOPE,
              "adapter":FC.ADAPTER,"catalog_sha256":self.catalog_sha256,"catalog_release":self.catalog_release,
              "profile_sha256":self.profile_sha256,"family":FC.FAMILY,"scientific_result":False}
        if self.captured_profile()["family"]==FB.FAMILY:
            return {**out,"schema":"df-fr/fixed-catalog-mature-feedback-plan/v0.1","scope":FB.SCOPE,
              "adapter":FB.ADAPTER,"catalog_sha256":self.catalog_sha256,"catalog_release":self.catalog_release,
              "profile_sha256":self.profile_sha256,"family":FB.FAMILY,"scientific_result":False}
        if self.captured_profile()["family"]==MINI_FAMILY:
            return {**out,"schema":"df-fr/fixed-catalog-scale-family-plan/v0.1","scope":MINI_SCOPE,
              "adapter":MINI_ADAPTER,"catalog_sha256":self.catalog_sha256,"catalog_release":self.catalog_release,
              "profile_sha256":self.profile_sha256,"family":MINI_FAMILY,"scientific_result":False}
        return {**out,"schema":"df-fr/fixed-catalog-contract-fixture-plan/v0.1",
                "scope":SCOPE,"adapter":ADAPTER,"catalog_sha256":self.catalog_sha256,
                "catalog_release":self.catalog_release,"profile_sha256":self.profile_sha256,
                "scientific_result":False}

def find(m,ident):
    for p in m["profiles"]:
        if p["experiment_id"]==ident:return p
    raise ResearchCatalogError("CATALOG_PROFILE_NOT_FOUND")

def obj_for(m,p):
    mini=p["family"]==MINI_FAMILY;feedback=p["family"]==FB.FAMILY;child=p["family"]==FC.FAMILY
    return {"schema":FC.SCHEMA if child else FB.SCHEMA if feedback else MINI_SCHEMA if mini else SPEC_SCHEMA,"experiment_id":p["experiment_id"],"run_id":"catalog-"+p["experiment_id"].lower(),
        "branch":"B","scope":FC.SCOPE if child else FB.SCOPE if feedback else MINI_SCOPE if mini else SCOPE,"adapter":FC.ADAPTER if child else FB.ADAPTER if feedback else MINI_ADAPTER if mini else ADAPTER,
        "protocol_sha256":digest(p),"implementation_sha256":FC_IMPLEMENTATION_SHA if child else FB_IMPLEMENTATION_SHA if feedback else MINI_IMPLEMENTATION_SHA if mini else IMPLEMENTATION_SHA,
        "seed":p["seed"],"seed_version":p["seed_version"],"budget_version":p["budget_version"],"budget_sha256":digest(p["budget"]),
        "catalog_sha256":digest(m),"catalog_release":m["release"],"profile_sha256":digest(p),"manifest":m}

def parse_obj(o):
    _fields(o,("schema","experiment_id","run_id","branch","scope","adapter","protocol_sha256","implementation_sha256","seed",
       "seed_version","budget_version","budget_sha256","catalog_sha256","catalog_release","profile_sha256","manifest"),"CATALOG_SPEC_FIELDS")
    m=manifest(o["manifest"]);p=find(m,o["experiment_id"])
    need(canonical(o)==canonical(obj_for(m,p)),"CATALOG_SPEC_MISMATCH")
    return CatalogSpec(o["experiment_id"],o["run_id"],"B",o["protocol_sha256"],o["implementation_sha256"],o["seed"],
        o["seed_version"],o["budget_version"],o["budget_sha256"],digest(o),o["catalog_sha256"],o["catalog_release"],o["profile_sha256"],canonical(m))

def list_installed(catalog_sha):
    m=installed(catalog_sha)
    return {"status":"FIXED_DATA_CATALOG_LIST","scope":m["scope"],"catalog_release":m["release"],"catalog_sha256":catalog_sha,
      "profiles":[{"experiment_id":p["experiment_id"],"profile_sha256":digest(p),"family":p["family"],"budget":p["budget"]} for p in m["profiles"]],
      "esa_granted":False,"real_orders":0,"scientific_computation":False}

def freeze(ident,catalog_sha,profile_sha):
    checked_hash(profile_sha);m=installed(catalog_sha);p=find(m,ident)
    need(digest(p)==profile_sha,"CATALOG_PROFILE_PIN_MISMATCH")
    o=obj_for(m,p);parse_obj(o);return canonical(o)

def same_profile(a,b):
    return isinstance(a,CatalogSpec) and isinstance(b,CatalogSpec) and (
        a.experiment_id,a.run_id,a.profile_sha256,a.implementation_sha256,a.budget_sha256)==(
        b.experiment_id,b.run_id,b.profile_sha256,b.implementation_sha256,b.budget_sha256)

def wrap(spec,result):
    status="COMPLETED_FIXED_CATALOG_MATURE_FEEDBACK_CHILD_ENGINEERING_CHECK" if spec.captured_profile()["family"]==FC.FAMILY else "COMPLETED_FIXED_CATALOG_MATURE_FEEDBACK_ENGINEERING_CHECK" if spec.captured_profile()["family"]==FB.FAMILY else "COMPLETED_FIXED_CATALOG_SCALE_FAMILY_ENGINEERING_CHECK" if spec.captured_profile()["family"]==MINI_FAMILY else "COMPLETED_FIXED_CATALOG_CONTRACT_FIXTURE"
    return {"status":status,**spec.plan(),"result":result,"result_sha256":digest(result)}

def validate_captured(spec):
    m=manifest(json.loads(spec.manifest_bytes));p=find(m,spec.experiment_id)
    need(spec==parse_obj(obj_for(m,p)),"CATALOG_CAPTURE_MISMATCH")
    verify_family(p["family"]);return p

def run(spec):
    # Compute only the bounded built-in family; data cannot choose a module.
    p=validate_captured(spec)
    if p["family"]==FC.FAMILY:
        try:actual=version("numpy")
        except PackageNotFoundError:raise ResearchCatalogError("NUMPY_NOT_INSTALLED") from None
        need(actual=="2.3.5","NUMPY_PIN")
        from .catalog_feedback_child_family import calculate
        from .catalog_feedback_child_contract import validate_result
        result=calculate(p)
        need(validate_result(p,result),"CATALOG_FEEDBACK_CHILD_RESULT_CONTRACT")
        verify_family(FC.FAMILY);return wrap(spec,result)
    if p["family"]==FB.FAMILY:
        try:actual=version("numpy")
        except PackageNotFoundError:raise ResearchCatalogError("NUMPY_NOT_INSTALLED") from None
        need(actual=="2.3.5","NUMPY_PIN")
        from .catalog_feedback_family import calculate
        from .catalog_feedback_contract import validate_result
        result=calculate(p)
        need(validate_result(p,result),"CATALOG_FEEDBACK_RESULT_CONTRACT")
        verify_family(FB.FAMILY);return wrap(spec,result)
    if p["family"]==MINI_FAMILY:
        try:actual=version("numpy")
        except PackageNotFoundError:raise ResearchCatalogError("NUMPY_NOT_INSTALLED") from None
        need(actual=="2.3.5","NUMPY_PIN")
        from .catalog_scale_family import calculate
        from .catalog_scale_family_contract import validate_result
        result=calculate(p)
        need(validate_result(p,result),"CATALOG_MINI_RESULT_CONTRACT")
        verify_family(MINI_FAMILY);return wrap(spec,result)
    from .catalog_fixture_family import calculate,independent_check
    result=calculate(p["values"])
    need(independent_check(p["values"],result),"CATALOG_FIXTURE_ORACLE")
    verify_family();return wrap(spec,result)

def verified_receipt(spec,receipt):
    try:
        p=validate_captured(spec)
        if p["family"]==FC.FAMILY:
            from .catalog_feedback_child_contract import validate_result
            result=receipt["result"]
            return validate_result(p,result) and canonical(receipt)==canonical(wrap(spec,result))
        if p["family"]==FB.FAMILY:
            from .catalog_feedback_contract import validate_result
            result=receipt["result"]
            return validate_result(p,result) and canonical(receipt)==canonical(wrap(spec,result))
        if p["family"]==MINI_FAMILY:
            from .catalog_scale_family_contract import validate_result
            result=receipt["result"]
            return validate_result(p,result) and canonical(receipt)==canonical(wrap(spec,result))
        from .catalog_fixture_family import independent_check
        result=receipt["result"]
        return independent_check(p["values"],result) and canonical(receipt)==canonical(wrap(spec,result))
    except (ValueError,TypeError,KeyError,OSError,RecursionError,OverflowError):return False
