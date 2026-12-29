"""Sealed R3 daily synthetic native research family candidate.

Pure contract helpers support in-memory tests against an existing ExperimentSpec.
Only package-pinned resources are admitted. Full native dispatch/install is separate.
This is a fixed existing-synthetic proof, NOT a generic market ingestion interface.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re
from .contract import canonical,digest
from .research_experiment import ExperimentSpec,ResearchExperimentError

SCHEMA="df-fr/fixed-formalized-knowledge-daily-r3/v0.1"
SCOPE="SYNTHETIC_FORMALIZED_KNOWLEDGE_DAILY_R3_ONLY"
ADAPTER="fixed_formalized_knowledge_daily_r3_v1"
EXPERIMENT="KNOWLEDGE_DAILY_R3_SYNTHETIC_V1"
RUN_ID="knowledge-daily-r3-001"
SEED=711
SEED_VERSION="R3_FIXED_RANDOM_GRAMMAR_V1"
BUDGET_VERSION="R3_FIXED_TWO_SCENE_DEV_OBS_V1"
BUDGET={"scenes":2,"bars_per_scene":64,"dev_candidates":2,"observation_candidates_per_arm":3,
        "arms":["FEEDBACK","RANDOM_GRAMMAR_CONTROL"],"reference_fee_bp":25,"dev_open_range":[23,41],
        "last_dev_maturity_open":42,"obs_open_range":[44,62],"faber_kernel_reference_months":24}
PINS={
    "knowledge_transfer_r3_engine.py":"33a0003c5c3c957f86e91374dc3046ba59a9fab57c02b9d5fc1a0972138c0b41",
    "knowledge_transfer_r3_batch.json":"f64794da553ef46459be1b9c7894dcc79176f42efb1302e7218e244609caaa7c",
    "daily_signal.py":"fe7007afb2009bbe8f23dbb622d764544b55b229647ee7aab8403854458c1783",
    "faber_kernel.py":"8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697",
    "knowledge_rsi2_source.txt":"e1757a2bb03f71cef67fd4a85f62bb5c2c7cceec532f324433a0fcec4beb19a6",
    "knowledge_sr01_source.txt":"40325ac6c5aa3e781da9a47c004cbf25177c6f7efdc627bcd83e5c43c4579f77",
}
# Exact independently reviewed R3 result (not author control list or receipt wrapper);
# prefilled historical synthetic oracle only. Worker will produce new wrapper receipt.
EXPECTED_RESULT_SHA="70a1dd2636dab797f53c0f67350c90f8c8498cf9b56139e64b786de01db676b0"
PROTOCOL_SHA=digest({"scope":SCOPE,"pins":PINS,"budget":BUDGET,"expected_result_sha256":EXPECTED_RESULT_SHA,
                     "evidence_commit":"d470a3acb049928c0c475edd949441da87b50927","source_policy":"SYNTHETIC_FIXED_NO_MARKET_INPUT"})

def need(x,why):
    if not x:raise ResearchExperimentError(why)

def module_sha():
    p=Path(__file__);need(p.is_file() and not p.is_symlink(),"KNOWLEDGE_FAMILY_FILE")
    x=p.read_bytes();need(len(x)<=65536,"KNOWLEDGE_FAMILY_SIZE")
    return sha256(x).hexdigest()

def check_resources(raws):
    need(type(raws)is dict and set(raws)==set(PINS),"KNOWLEDGE_RESOURCE_SET")
    for k,b in raws.items():
        need(type(b)is bytes and len(b)<=65536 and sha256(b).hexdigest()==PINS[k],"KNOWLEDGE_RESOURCE_PIN")

def resources():
    root=Path(__file__).resolve().parent
    out={}
    for k in PINS:
        p=root/k;need(p.is_file() and not p.is_symlink(),"KNOWLEDGE_RESOURCE_FILE")
        with p.open("rb") as f:out[k]=f.read(65537)
    check_resources(out);return out

def pin():
    resources()

def _obj(impl,raws):
    check_resources(raws)
    need(type(impl)is str and re.fullmatch("[a-f0-9]{64}",impl) is not None,"KNOWLEDGE_IMPLEMENTATION_SHA")
    return {"schema":SCHEMA,"experiment_id":EXPERIMENT,"run_id":RUN_ID,"branch":"B","scope":SCOPE,
            "adapter":ADAPTER,"protocol_sha256":PROTOCOL_SHA,"implementation_sha256":impl,
            "seed":SEED,"seed_version":SEED_VERSION,"budget_version":BUDGET_VERSION,"budget_sha256":digest(BUDGET)}

@dataclass(frozen=True)
class KnowledgeDailySpec(ExperimentSpec):
    @property
    def market_id(self):return "SYNTHETIC.DAILY.KNOWLEDGE_R3"
    def plan(self):
        return {**super().plan(),"schema":"df-fr/fixed-formalized-knowledge-daily-r3-plan/v0.1",
                "scope":SCOPE,"adapter":ADAPTER,"decision_eligible":False,"formal_acceptance":"NOT_ESTABLISHED"}

def _parse(o,impl,raws):
    v=_obj(impl,raws)
    need(type(o)is dict and canonical(o)==canonical(v),"KNOWLEDGE_FIXED_SPEC")
    return KnowledgeDailySpec(EXPERIMENT,RUN_ID,"B",PROTOCOL_SHA,impl,SEED,SEED_VERSION,BUDGET_VERSION,digest(BUDGET),digest(o))

def _capture(protocol,implementation,seed,seed_version,budget_version,budget_sha,impl,raws):
    v=_obj(impl,raws)
    need(type(seed)is int and all(type(x)is str for x in (protocol,implementation,seed_version,budget_version,budget_sha)),"KNOWLEDGE_CAPTURE_TYPES")
    need((protocol,implementation,seed,seed_version,budget_version,budget_sha)==(v["protocol_sha256"],v["implementation_sha256"],v["seed"],v["seed_version"],v["budget_version"],v["budget_sha256"]),"KNOWLEDGE_CAPTURE_PIN")
    return canonical(v)

def obj():return _obj(module_sha(),resources())
def parse_obj(o):return _parse(o,module_sha(),resources())
def capture(protocol,implementation,seed,seed_version,budget_version,budget_sha):
    return _capture(protocol,implementation,seed,seed_version,budget_version,budget_sha,module_sha(),resources())

def _wrap(s,r):
    need(type(r)is dict and digest(r)==EXPECTED_RESULT_SHA,"KNOWLEDGE_RESULT_ORACLE_MISMATCH")
    return {"status":"COMPLETED_FIXED_FORMALIZED_KNOWLEDGE_R3",**s.plan(),"result":r,"result_sha256":digest(r)}

def _verify(s,receipt,impl,raws):
    try:
        need(type(s)is KnowledgeDailySpec and s==_parse(_obj(impl,raws),impl,raws),"KNOWLEDGE_FIXED_SPEC")
        need(type(receipt)is dict,"KNOWLEDGE_RECEIPT")
        return canonical(receipt)==canonical(_wrap(s,receipt["result"]))
    except (ValueError,TypeError,KeyError,OSError,ArithmeticError):return False

def run(s):
    impl=module_sha();raws=resources()
    need(type(s)is KnowledgeDailySpec and s==_parse(_obj(impl,raws),impl,raws),"KNOWLEDGE_FIXED_SPEC")
    # Existing source-pinned compiler and economy; imports fixed package name only.
    from . import knowledge_transfer_r3_engine as pilot
    srcs={"rsi2":raws["knowledge_rsi2_source.txt"],"supertrend_tv_10_3":raws["daily_signal.py"],
          "faber_rank_equal":raws["faber_kernel.py"],"conditional_net_mean":raws["knowledge_sr01_source.txt"]}
    z=pilot.run(pilot.parse(raws["knowledge_transfer_r3_batch.json"]),srcs)
    resources()  # recheck exact package after fixed computation
    return _wrap(s,z)

def verified_receipt(s,r):
    # No repeat economic evaluation; exact frozen R3 oracle and receipt envelope verification.
    try:return _verify(s,r,module_sha(),resources())
    except (ValueError,TypeError,OSError):return False
