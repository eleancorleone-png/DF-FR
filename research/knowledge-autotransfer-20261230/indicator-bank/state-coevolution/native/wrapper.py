"""Internal synthetic fixed-family state-and-strategy integration.

Only the named package resources pinned below are admissible. No caller paths,
live market/account data, dynamic module name, arbitrary code, real orders,
formal qualification or deployment. The build-time pins are populated only
from an independently checked fixed engineering run.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re
from .contract import canonical,digest
from .research_experiment import ExperimentSpec,ResearchExperimentError

SCHEMA="df-fr/fixed-state-strategy-synthetic/v0.1"
SCOPE="SYNTHETIC_STATE_STRATEGY_ONLY"
ADAPTER="fixed_state_strategy_v1"
EXPERIMENT="STATE_STRATEGY_SYNTHETIC_V1"
RUN_ID="state-strategy-001"
SEED=3031
SEED_VERSION="FIXED_ENGINE_SEEDS_V1"
BUDGET_VERSION="FIXED_INTEGRATED_STATE_STRATEGY_V1"
PINS={"state_r3_adapter.py":"7062a4309f7d3982e1879659e08fc2bf684a579d5b312af1bf65b55727571e76","state_r3_provider.json":"01f9beb66b704df9dd11f27ba13581be4d85367d5111f41534a3c001d93cad81","state_ast_source.txt":"2332e393dced8df2590ffc925d4eda48d2a453729524505bb063c99cacfb0857","state_daily_source.txt":"fe7007afb2009bbe8f23dbb622d764544b55b229647ee7aab8403854458c1783","state_rsi_source.txt":"e1757a2bb03f71cef67fd4a85f62bb5c2c7cceec532f324433a0fcec4beb19a6","state_economic_source.txt":"8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697","state_ta_utils.txt":"f1f26e33f1ef2ce6e2b4c8d5f32d8529c0197648025f94949d09a9222a524590","state_ta_trend.txt":"fa5c348404266086cbcf54305ab342e2841b24e5a9f42091a4a7df5b32c12c7a","state_ta_momentum.txt":"e6e1624dfcb4ad55dfbc6ff80a5908c2c05b7817efd35a4dbe1a5f25d493a3d7","state_ta_volatility.txt":"9d08f627b2f9069e9f3e72d1edbceab8d7512006246aef3e6001e6ea3295afc8","state_ta_volume.txt":"a9fc634050ef81defcb2fe37284fa5310242dbee80ae381ab26f225ac74f8984","state_ta_LICENSE.txt":"f4be1f16528123c4f41c55b91d52b7c07c12022f6acd75a7c4b3e461434600f0","state_knowledge_batch01.json":"f64794da553ef46459be1b9c7894dcc79176f42efb1302e7218e244609caaa7c","state_core_v3r1.py":"894b54653c65866de023c10a22a04dd5608408f630aec88b0c0eb63bef44e650","state_strategy_coevolution_v4.py":"7ef85b0b540e2c51f115d6ef118e7ce066bd8520c0dcc252f99c00c18151d299"}
BUDGET={"seed":3031,"rows":128,"proposals_per_batch":2,"mutation_cadence":12,"minimum_support":3,"fee":0.0025,"arms":["unconditional","fixed","adaptive"]}
EXPECTED_RESULT_SHA="1f54e91425e2bff442b8b2ef16fbc8f702d0cf9bf6e4d5f8b3d0c2c286bd14f5"
PROTOCOL_SHA=digest({"scope":SCOPE,"pins":PINS,"budget":BUDGET,"expected_result_sha256":EXPECTED_RESULT_SHA})
def need(ok,reason):
    if not ok:raise ResearchExperimentError(reason)
def module_sha():
    p=Path(__file__);need(p.is_file() and not p.is_symlink(),"STATE_FAMILY_FILE")
    x=p.read_bytes();need(len(x)<=65536,"STATE_FAMILY_SIZE")
    return sha256(x).hexdigest()
def check_resources(raws):
    need(type(raws) is dict and set(raws)==set(PINS),"STATE_RESOURCE_SET")
    for k,b in raws.items():
        need(type(b) is bytes and len(b)<=1000000 and sha256(b).hexdigest()==PINS[k],"STATE_RESOURCE_PIN")
def resources():
    root=Path(__file__).resolve().parent
    out={}
    for k in PINS:
        p=root/k
        need(p.is_file() and not p.is_symlink(),"STATE_RESOURCE_FILE")
        with p.open("rb") as f:out[k]=f.read(1000001)
    check_resources(out)
    return out
def pin():resources()
def _obj(impl,raws):
    check_resources(raws)
    need(type(impl)is str and re.fullmatch("[a-f0-9]{64}",impl) is not None,"STATE_IMPLEMENTATION_SHA")
    return {"schema":SCHEMA,"experiment_id":EXPERIMENT,"run_id":RUN_ID,"branch":"B","scope":SCOPE,
            "adapter":ADAPTER,"protocol_sha256":PROTOCOL_SHA,"implementation_sha256":impl,
            "seed":SEED,"seed_version":SEED_VERSION,"budget_version":BUDGET_VERSION,"budget_sha256":digest(BUDGET)}
@dataclass(frozen=True)
class StateStrategySpec(ExperimentSpec):
    @property
    def market_id(self):return "SYNTHETIC.STATE_STRATEGY"
    def plan(self):
        return {**super().plan(),"schema":"df-fr/fixed-state-strategy-plan/v0.1",
                "scope":SCOPE,"adapter":ADAPTER,"decision_eligible":False,"formal_acceptance":"NOT_ESTABLISHED"}
def _parse(o,impl,raws):
    v=_obj(impl,raws)
    need(type(o)is dict and canonical(o)==canonical(v),"STATE_FIXED_SPEC")
    return StateStrategySpec(EXPERIMENT,RUN_ID,"B",PROTOCOL_SHA,impl,SEED,SEED_VERSION,BUDGET_VERSION,digest(BUDGET),digest(o))
def _capture(protocol,implementation,seed,seed_version,budget_version,budget_sha,impl,raws):
    v=_obj(impl,raws)
    need(type(seed)is int and all(type(x)is str for x in (protocol,implementation,seed_version,budget_version,budget_sha)),"STATE_CAPTURE_TYPES")
    need((protocol,implementation,seed,seed_version,budget_version,budget_sha)==(v["protocol_sha256"],v["implementation_sha256"],v["seed"],v["seed_version"],v["budget_version"],v["budget_sha256"]),"STATE_CAPTURE_PIN")
    return canonical(v)
def obj():return _obj(module_sha(),resources())
def parse_obj(o):return _parse(o,module_sha(),resources())
def capture(protocol,implementation,seed,seed_version,budget_version,budget_sha):
    return _capture(protocol,implementation,seed,seed_version,budget_version,budget_sha,module_sha(),resources())
def _wrap(s,r):
    need(type(r)is dict and digest(r)==EXPECTED_RESULT_SHA,"STATE_RESULT_ORACLE_MISMATCH")
    return {"status":"COMPLETED_FIXED_STATE_STRATEGY_SYNTHETIC",**s.plan(),"result":r,"result_sha256":digest(r)}
def _verify(s,receipt,impl,raws):
    try:
        need(type(s)is StateStrategySpec and s==_parse(_obj(impl,raws),impl,raws),"STATE_FIXED_SPEC")
        need(type(receipt)is dict,"STATE_RECEIPT")
        return canonical(receipt)==canonical(_wrap(s,receipt["result"]))
    except (ValueError,TypeError,KeyError,OSError,ArithmeticError):return False
def verified_receipt(s,r):
    try:return _verify(s,r,module_sha(),resources())
    except (ValueError,TypeError,OSError):return False
def _compute(s,impl,raws, r3,core,strategy):
    need(type(s)is StateStrategySpec and s==_parse(_obj(impl,raws),impl,raws),"STATE_FIXED_SPEC")
    source_names={"ast":"state_ast_source.txt","daily":"state_daily_source.txt","rsi":"state_rsi_source.txt","economic":"state_economic_source.txt","ta_utils":"state_ta_utils.txt","ta_trend":"state_ta_trend.txt","ta_momentum":"state_ta_momentum.txt","ta_volatility":"state_ta_volatility.txt","ta_volume":"state_ta_volume.txt","ta_license":"state_ta_LICENSE.txt"}
    sources={k:raws[v].decode("utf-8") for k,v in source_names.items()}
    z=strategy.run(r3,core,sources,raws["state_r3_provider.json"].decode("utf-8"),raws["state_knowledge_batch01.json"].decode("utf-8"),seed=3031,n=128)
    return _wrap(s,z)
def run(s):
    impl=module_sha();raws=resources()
    from . import state_r3_adapter as r3,state_core_v3r1 as core,state_strategy_coevolution_v4 as strategy
    root=Path(__file__).resolve().parent
    for m,k in [(r3,"state_r3_adapter.py"),(core,"state_core_v3r1.py"),(strategy,"state_strategy_coevolution_v4.py")]:
        need(Path(m.__file__).resolve()==(root/k).resolve(),"STATE_MODULE_LOCATION")
    z=_compute(s,impl,raws,r3,core,strategy)
    resources()
    return z

