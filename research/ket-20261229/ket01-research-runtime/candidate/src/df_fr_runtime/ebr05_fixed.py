"""Sealed EBR05 historically exposed reference experiment; not a strategy or execution adapter."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import json
from .contract import canonical,digest,_fields,LIMIT_BYTES,ContractError
from .research_experiment import ExperimentSpec,ResearchExperimentError
SCHEMA="df-fr/fixed-ebr05-reference-state-spec/v0.1"
SCOPE="FIXED_EXPOSED_EBR05_REFERENCE_STATE_RESEARCH_ONLY"
ADAPTER="fixed_ebr05_reference_state_v1"
EXPERIMENT="EBR05_MARKET_STATE_EXPERTS"
RUN_ID="ebr05-market-state-001"
PROTOCOL_SHA="05feb56d21b4c21fc20ddd93ec2a41f25a7e6fc29b9e04296d7aa596583f904a"
COMPUTE_SHA="4d5a143c4e6521e50516f73cac3cf6278d131c16ce85300c26aab1b0f50adbe9"
CAPTURE_SHA="614da407dfd4c80b662efd6a1db9659d9230bdacac3cc311133c746bfbaa55cf"
SOURCE={"fama_french":"0b04328f5d25a6037281de3d7778ebd3932aebffba6fd4eb3fdfec44d4ba5a06","feds2021":"4a4bcdf5694c254b2c372d9694a28a8581103a0dcdf10fc36b60231edee8984d"}
BUDGET={"training_months":94,"evaluation_months":120,"panel_months":240,"arms":10,"costs_bps":[0,10,25,50],"bootstrap_replicates":2000,"bootstrap_block_months":12,"bootstrap_seed":2026122805,"route_seed":20261228051}
SEED=2026122805
def need(ok,why):
    if not ok:raise ResearchExperimentError(why)
def pin_file(name,pin,limit=65536):
    f=Path(__file__).resolve().parent/name
    need(f.is_file() and not f.is_symlink(),"EBR05_FIXED_ARTIFACT_PATH")
    with f.open("rb") as stream:b=stream.read(limit+1)
    need(len(b)<=limit and sha256(b).hexdigest()==pin,"EBR05_FIXED_ARTIFACT_PIN")
def verify_artifacts():
    pin_file("ebr05_compute.py",COMPUTE_SHA)
    pin_file("ebr05_capture.py",CAPTURE_SHA)
    pin_file("ebr05_protocol.json",PROTOCOL_SHA)
def module_sha():return sha256(Path(__file__).read_bytes()).hexdigest()
def validate_panel(panel):
    verify_artifacts()
    from .ebr05_compute import validate_panel as verify_science_panel
    need(verify_science_panel(panel)==digest(panel),"EBR05_CANONICAL_PANEL_MISMATCH")
    return panel
def base_object(panel):
    validate_panel(panel)
    return {"schema":SCHEMA,"scope":SCOPE,"adapter":ADAPTER,"branch":"B","experiment_id":EXPERIMENT,"run_id":RUN_ID,
            "seed":SEED,"seed_version":"fixed_ebr05_v1","budget_version":"ebr05_fixed_240m_v1","budget_sha256":digest(BUDGET),"protocol_sha256":PROTOCOL_SHA,
            "implementation_sha256":module_sha(),"compute_sha256":COMPUTE_SHA,"capture_sha256":CAPTURE_SHA,"source_pins":SOURCE,
            "panel_sha256":digest(panel),"panel":panel}
@dataclass(frozen=True)
class Ebr05Spec(ExperimentSpec):
    panel_sha256:str
    panel_bytes:bytes
    @property
    def source_sha256(self):return digest(SOURCE)
    @property
    def market_id(self):return "REFERENCE.FF_FEDS.RESEARCH_ONLY"
    def captured_panel(self):return json.loads(self.panel_bytes)
    def plan(self):
        return {"schema":"df-fr/fixed-ebr05-reference-state-plan/v0.1","scope":SCOPE,"adapter":ADAPTER,"branch":self.branch,
                "experiment_id":self.experiment_id,"run_id":self.run_id,"spec_sha256":self.spec_sha256,"source_sha256":self.source_sha256,
                "source_pins":SOURCE,"panel_sha256":self.panel_sha256,"protocol_sha256":self.protocol_sha256,
                "implementation_sha256":self.implementation_sha256,"compute_sha256":COMPUTE_SHA,"capture_sha256":CAPTURE_SHA,
                "seed":self.seed,"seed_version":self.seed_version,"budget_version":self.budget_version,"budget_sha256":self.budget_sha256,
                "market_id":self.market_id,"historical_data_access":True,"worker_raw_historical_data_access":False,
                "captured_panel_only":True,"historical_first_availability":"UNKNOWN","independent_oos":False,
                "qualification":"NOT_EVALUATED","esa_granted":False,"real_execution_authorized":False,"real_orders":0,"new_market_requests":0}
def parse_obj(o):
    verify_artifacts()
    _fields(o,("schema","scope","adapter","branch","experiment_id","run_id","seed","seed_version","budget_version","budget_sha256","protocol_sha256","implementation_sha256","compute_sha256","capture_sha256","source_pins","panel_sha256","panel"),"EBR05_SPEC_FIELDS")
    expected=base_object(o["panel"])
    need(canonical(o)==canonical(expected),"EBR05_SPEC_BINDING")
    return Ebr05Spec(o["experiment_id"],o["run_id"],"B",o["protocol_sha256"],o["implementation_sha256"],o["seed"],o["seed_version"],o["budget_version"],o["budget_sha256"],digest(o),o["panel_sha256"],canonical(o["panel"]))
def capture_panel(panel):
    # Only fixed verified private capture caller may invoke this; arbitrary public task-submit remains refused.
    verify_artifacts();o=base_object(panel);raw=canonical(o)
    need(len(raw)<=LIMIT_BYTES,"EBR05_SPEC_LIMIT");parse_obj(o)
    return raw
def validate_spec(spec):
    need(type(spec) is Ebr05Spec,"EBR05_SPEC_TYPE")
    panel=spec.captured_panel();need(spec==parse_obj(base_object(panel)),"EBR05_SPEC_MISMATCH")
    return panel
def wrap(spec,result):
    return {"status":"COMPLETED_FIXED_EXPOSED_EBR05_REFERENCE_EXPERIMENT",**spec.plan(),"result":result,"result_sha256":digest(result)}
def run(spec):
    panel=validate_spec(spec)
    from .ebr05_compute import compute,validate_result
    result=compute(panel)
    need(type(result) is dict and validate_result(panel,result) is True,"EBR05_RESULT_ORACLE")
    need(len(canonical(result))<=LIMIT_BYTES,"EBR05_RESULT_LIMIT")
    validate_spec(spec);return wrap(spec,result)
def verified_receipt(spec,receipt):
    try:
        panel=validate_spec(spec);from .ebr05_compute import validate_result
        result=receipt["result"]
        return type(result) is dict and len(canonical(result))<=LIMIT_BYTES and validate_result(panel,result) is True and canonical(receipt)==canonical(wrap(spec,result))
    except (ValueError,TypeError,KeyError,OSError,OverflowError,RecursionError):return False
