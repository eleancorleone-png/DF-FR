"""Data-only finite catalog; no dynamic import, code loader or arbitrary input.

The reviewed operator-installed data wheel is the admission trust boundary.
A manifest digest detects changes, not author authenticity. Only the one
internal integer contract fixture family is implemented; no scientific or
trading claim. New algorithm families still need separately reviewed code.
"""
from dataclasses import dataclass
from hashlib import sha256
from importlib.metadata import distribution,PackageNotFoundError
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
MAX_CATALOG_BYTES=16384
class ResearchCatalogError(ValueError):pass
def need(ok,reason):
    if not ok:raise ResearchCatalogError(reason)
def verify_family():
    root=Path(__file__).resolve().parent
    with (root/"catalog_fixture_family.py").open("rb") as f:raw=f.read(65537)
    need(len(raw)<=65536 and sha256(raw).hexdigest()==IMPLEMENTATION_SHA,"CATALOG_BUILTIN_IMPLEMENTATION_PIN")

def profile(p):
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
    need(m["schema"]==CAT_SCHEMA and m["scope"]==SCOPE and type(m["release"]) is str
         and re.fullmatch(r"[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}",m["release"]) is not None,"CATALOG_IDENTITY")
    rows=m["profiles"];need(type(rows) is list and 1<=len(rows)<=16,"CATALOG_PROFILE_COUNT")
    ids=[profile(p)["experiment_id"] for p in rows]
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
    verify_family()
    return m

@dataclass(frozen=True)
class CatalogSpec(ExperimentSpec):
    catalog_sha256:str
    catalog_release:str
    profile_sha256:str
    manifest_bytes:bytes
    @property
    def market_id(self):return "SYNTHETIC.ENGINEERING_CONTRACT_FIXTURE"
    def captured_profile(self):
        m=manifest(json.loads(self.manifest_bytes))
        return find(m,self.experiment_id)
    def plan(self):
        out=super().plan()
        return {**out,"schema":"df-fr/fixed-catalog-contract-fixture-plan/v0.1",
                "scope":SCOPE,"adapter":ADAPTER,"catalog_sha256":self.catalog_sha256,
                "catalog_release":self.catalog_release,"profile_sha256":self.profile_sha256,
                "scientific_result":False}

def find(m,ident):
    for p in m["profiles"]:
        if p["experiment_id"]==ident:return p
    raise ResearchCatalogError("CATALOG_PROFILE_NOT_FOUND")

def obj_for(m,p):
    return {"schema":SPEC_SCHEMA,"experiment_id":p["experiment_id"],"run_id":"catalog-"+p["experiment_id"].lower(),
        "branch":"B","scope":SCOPE,"adapter":ADAPTER,"protocol_sha256":digest(p),"implementation_sha256":IMPLEMENTATION_SHA,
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
    return {"status":"FIXED_DATA_CATALOG_LIST","scope":SCOPE,"catalog_release":m["release"],"catalog_sha256":catalog_sha,
      "profiles":[{"experiment_id":p["experiment_id"],"profile_sha256":digest(p),"family":FAMILY,"budget":p["budget"]} for p in m["profiles"]],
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
    return {"status":"COMPLETED_FIXED_CATALOG_CONTRACT_FIXTURE",**spec.plan(),"result":result,"result_sha256":digest(result)}

def validate_captured(spec):
    m=manifest(json.loads(spec.manifest_bytes));p=find(m,spec.experiment_id)
    need(spec==parse_obj(obj_for(m,p)),"CATALOG_CAPTURE_MISMATCH")
    verify_family();return p

def run(spec):
    # Compute only the bounded built-in family; data cannot choose a module.
    p=validate_captured(spec)
    from .catalog_fixture_family import calculate,independent_check
    result=calculate(p["values"])
    need(independent_check(p["values"],result),"CATALOG_FIXTURE_ORACLE")
    verify_family();return wrap(spec,result)

def verified_receipt(spec,receipt):
    try:
        p=validate_captured(spec)
        from .catalog_fixture_family import independent_check
        result=receipt["result"]
        return independent_check(p["values"],result) and canonical(receipt)==canonical(wrap(spec,result))
    except (ValueError,TypeError,KeyError,OSError,RecursionError,OverflowError):return False
