"""Fixed sealed Faber transfer, research-only; no generic script dispatch."""
from dataclasses import dataclass
from pathlib import Path
from hashlib import sha256
import json
from .contract import canonical,digest,_fields,LIMIT_BYTES
from .research_experiment import ExperimentSpec,ResearchExperimentError
SCHEMA="df-fr/fixed-faber-transfer-spec/v0.1"
SCOPE="FIXED_EXPOSED_FABER_TRANSFER_RESEARCH_ONLY"
FIXTURE_SCOPE="SYNTHETIC_FABER_WORKER_FIXTURE_ONLY"
ADAPTER="fixed_faber_transfer_v1"
SOURCE="1eb28f260f86ea45f67271a1587e5dd2bf7739809992f34fa566683f953a028f"
PROTOCOL_SHA="54eddf7713f8f5564eee317cbeb7c19721fbf8d2ebddb458e596866a31e3dab6"
COMPUTE_SHA="0880814be47a83263effe7c85396c773a6baf5c2f0d3ba4fd7db9d7e1f3fa065"
CAPTURE_SHA="c4440358f5c3f261e9c8c2fffe6a18965c999fa4a8c9981418cf1d4e5325f015"
KERNEL_SHA="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697"
BUDGET={"panel_months":72,"evaluation_months":60,"industry_count":10,"arms":["strict","hold5","equal"],"costs_bps":[0,10,25,50],"bootstrap_replicates":2000,"bootstrap_block_months":12,"seed":2026122821}
def need(ok,r):
 if not ok:raise ResearchExperimentError(r)
def verify_artifacts():
 for name,pin in [("faber_protocol.json",PROTOCOL_SHA),("faber_compute.py",COMPUTE_SHA),("faber_capture.py",CAPTURE_SHA),("faber_kernel.py",KERNEL_SHA)]:
  f=Path(__file__).resolve().parent/name;need(f.is_file() and not f.is_symlink(),"FABER_ARTIFACT_PATH");raw=f.read_bytes();need(len(raw)<=65536 and sha256(raw).hexdigest()==pin,"FABER_ARTIFACT_PIN")
def module_sha():return sha256(Path(__file__).read_bytes()).hexdigest()
def base_object(panel):
 verify_artifacts()
 from .faber_compute import validate_panel
 validate_panel(panel);synthetic=panel["kind"]=="SYNTHETIC_FIXTURE_ONLY"
 return {"schema":SCHEMA,"scope":FIXTURE_SCOPE if synthetic else SCOPE,"adapter":ADAPTER,"branch":"B","experiment_id":"FABER_TRANSFER_FIXTURE" if synthetic else "FABER_HOLD5_TRANSFER","run_id":"faber-transfer-fixture-001" if synthetic else "faber-transfer-2020-24-001","seed":2026122821,"seed_version":"fixed-faber-v1","budget_version":"faber-72-60-v1","budget_sha256":digest(BUDGET),"protocol_sha256":PROTOCOL_SHA,"implementation_sha256":module_sha(),"compute_sha256":COMPUTE_SHA,"capture_sha256":CAPTURE_SHA,"kernel_sha256":KERNEL_SHA,"source_pin":None if synthetic else SOURCE,"panel_sha256":digest(panel),"panel":panel}
@dataclass(frozen=True)
class FaberSpec(ExperimentSpec):
 panel_sha256:str
 panel_bytes:bytes
 @property
 def source_sha256(self):return digest({"source_pin":None if self.fixture else SOURCE,"panel_sha256":self.panel_sha256})
 @property
 def fixture(self):return self.experiment_id=="FABER_TRANSFER_FIXTURE"
 @property
 def market_id(self):return "SYNTHETIC.FABER.RESEARCH_ONLY" if self.fixture else "REFERENCE.FF10.FABER.RESEARCH_ONLY"
 def captured_panel(self):return json.loads(self.panel_bytes)
 def plan(self):
  return {"schema":"df-fr/fixed-faber-transfer-plan/v0.1","scope":FIXTURE_SCOPE if self.fixture else SCOPE,"adapter":ADAPTER,"branch":self.branch,"experiment_id":self.experiment_id,"run_id":self.run_id,"spec_sha256":self.spec_sha256,"source_sha256":self.source_sha256,"source_pin":None if self.fixture else SOURCE,"panel_sha256":self.panel_sha256,"protocol_sha256":self.protocol_sha256,"implementation_sha256":self.implementation_sha256,"compute_sha256":COMPUTE_SHA,"capture_sha256":CAPTURE_SHA,"kernel_sha256":KERNEL_SHA,"seed":self.seed,"seed_version":self.seed_version,"budget_version":self.budget_version,"budget_sha256":self.budget_sha256,"market_id":self.market_id,"historical_data_access":not self.fixture,"worker_raw_historical_data_access":False,"captured_panel_only":True,"historical_first_availability":"UNKNOWN","independent_oos":False,"qualification":"NOT_EVALUATED","esa_granted":False,"real_execution_authorized":False,"real_orders":0,"new_market_requests":0}
def parse_obj(o):
 verify_artifacts()
 _fields(o,("schema","scope","adapter","branch","experiment_id","run_id","seed","seed_version","budget_version","budget_sha256","protocol_sha256","implementation_sha256","compute_sha256","capture_sha256","kernel_sha256","source_pin","panel_sha256","panel"),"FABER_SPEC_FIELDS")
 expected=base_object(o["panel"]);need(canonical(o)==canonical(expected),"FABER_SPEC_BINDING")
 return FaberSpec(o["experiment_id"],o["run_id"],"B",o["protocol_sha256"],o["implementation_sha256"],o["seed"],o["seed_version"],o["budget_version"],o["budget_sha256"],digest(o),o["panel_sha256"],canonical(o["panel"]))
def capture_panel(panel):
 o=base_object(panel);raw=canonical(o);need(len(raw)<=LIMIT_BYTES,"FABER_SPEC_LIMIT");parse_obj(o);return raw
def validate_spec(spec):
 need(type(spec) is FaberSpec,"FABER_SPEC_TYPE");panel=spec.captured_panel();need(spec==parse_obj(base_object(panel)),"FABER_SPEC_MISMATCH");return panel
def wrap(spec,result):return {"status":"COMPLETED_FIXED_FABER_RESEARCH_EXPERIMENT",**spec.plan(),"result":result,"result_sha256":digest(result)}
def run(spec):
 panel=validate_spec(spec)
 from .faber_compute import compute,validate_result
 result=compute(panel);need(validate_result(panel,result),"FABER_RESULT_ORACLE");need(len(canonical(result))<=LIMIT_BYTES,"FABER_RESULT_LIMIT");validate_spec(spec);return wrap(spec,result)
def verified_receipt(spec,receipt):
 try:
  panel=validate_spec(spec)
  from .faber_compute import validate_result
  r=receipt["result"];return type(r) is dict and len(canonical(r))<=LIMIT_BYTES and validate_result(panel,r) and canonical(receipt)==canonical(wrap(spec,r))
 except (ValueError,TypeError,KeyError,OSError,OverflowError,RecursionError):return False
