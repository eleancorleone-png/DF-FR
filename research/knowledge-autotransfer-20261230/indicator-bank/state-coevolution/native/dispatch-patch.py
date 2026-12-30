"""Deterministic patch of only three fixed existing dispatch modules.
No disk writes, no runtime generic admission, no arbitrary version acceptance.
"""
from hashlib import sha256
WRAPPER_SHA="33b6ff57ef44402cd3e242e7a7e3fb73cff302a777844aeae4a9c8b8114a7989"
BASE={
 "KET01_archived":{"contract.py":"93d54d48b8fe0498245d107a90c6f350de738268375f8c51918b82d4b2eb3064",
 "research_experiment.py":"f01e2a690d578f3e1f114b1476d6d920e1b906ff25bca306af5c1598b49be3be",
 "batch_worker.py":"d0e45aa42a3808cc2a13388165fddae8f6366bc61b93aa5887ab9c05e1e991ea"},
 "dailyproto1_recorded":{"contract.py":"21e6af48dc7ae18e98ccf9c79fab1fd99c8a72784bdd87b289d4bfd2413fd775",
 "research_experiment.py":"1507de74bcc781ae50e3b0fa8590fa8dbf22ec1026affc4e6a9dce3fea8c8c7c",
 "batch_worker.py":"2caa3db1ca8e8f7fbc62355d12217dbef8c9123e08d200ed326287cc0c1dbada"}
}
def add_before(s,needle,extra):
    if s.count(needle)!=1:raise ValueError("DISPATCH_ANCHOR")
    return s.replace(needle,extra+needle,1)
def patch_sources(sources,wrapper_sha):
    # This required fixed wrapper digest is hard-coded at reviewed build time.
    if wrapper_sha!=WRAPPER_SHA:raise ValueError("STATE_WRAPPER_PIN")
    if type(sources)is not dict or set(sources)!=set(BASE["KET01_archived"]):raise ValueError("DISPATCH_SET")
    hashes={k:sha256(v.encode("utf-8")).hexdigest() for k,v in sources.items()}
    versions=[k for k,v in BASE.items() if v==hashes]
    if len(versions)!=1:raise ValueError("DISPATCH_BASE_PIN")
    c=sources["contract.py"]
    anchor="    if type(obj) is dict and obj.get('schema')=='df-fr/synthetic-virtual-match-fixture-spec/v0.1':\n"
    c=add_before(c,anchor,"    if type(obj) is dict and obj.get('schema')=='df-fr/fixed-state-strategy-synthetic/v0.1':\n        from .research_experiment import _verify_fixed_added_family\n        _verify_fixed_added_family('state_strategy_fixed.py')\n        from .state_strategy_fixed import parse_obj\n        return parse_obj(obj)\n")
    e=sources["research_experiment.py"]
    freeze="def freeze(experiment_id,protocol_sha256,implementation_sha256,seed,seed_version,budget_version,budget_sha256):\n"
    e=e.replace(freeze,freeze+"    if experiment_id=='STATE_STRATEGY_SYNTHETIC_V1':\n        _verify_fixed_added_family('state_strategy_fixed.py')\n        from .state_strategy_fixed import capture\n        return capture(protocol_sha256,implementation_sha256,seed,seed_version,budget_version,budget_sha256)\n",1) if e.count(freeze)==1 else (_ for _ in ()).throw(ValueError("FREEZE_ANCHOR"))
    e=add_before(e,"_FIXED_ADDED_FAMILIES = {","")
    e=e.replace("_FIXED_ADDED_FAMILIES = {","_FIXED_ADDED_FAMILIES = {\"state_strategy_fixed.py\":\""+WRAPPER_SHA+"\",",1)
    run="def run(spec):\n"
    if e.count(run)!=1:raise ValueError("RUN_ANCHOR")
    e=e.replace(run,run+"    if type(spec).__module__==__package__+'.state_strategy_fixed':\n        _verify_fixed_added_family('state_strategy_fixed.py')\n        from .state_strategy_fixed import StateStrategySpec,run as run_state_strategy\n        need(type(spec) is StateStrategySpec,'ADDED_FAMILY_SPEC')\n        return run_state_strategy(spec)\n",1)
    verify="def verified_receipt(spec,receipt):\n"
    if e.count(verify)!=1:raise ValueError("VERIFY_ANCHOR")
    e=e.replace(verify,verify+"    if type(spec).__module__==__package__+'.state_strategy_fixed':\n        try:\n            _verify_fixed_added_family('state_strategy_fixed.py')\n            from .state_strategy_fixed import StateStrategySpec,verified_receipt as verify_state_strategy\n            return type(spec) is StateStrategySpec and verify_state_strategy(spec,receipt)\n        except (ValueError,OSError):return False\n",1)
    b=sources["batch_worker.py"]
    dependency="def dependency(spec):\n"
    if b.count(dependency)!=1:raise ValueError("DEPENDENCY_ANCHOR")
    b=b.replace(dependency,dependency+"    if type(spec).__module__==__package__+'.state_strategy_fixed':\n        try:\n            from .research_experiment import _verify_fixed_added_family\n            _verify_fixed_added_family('state_strategy_fixed.py')\n            from .state_strategy_fixed import StateStrategySpec,pin\n            pin()\n            if type(spec) is StateStrategySpec:return None\n        except (ValueError,OSError):return 'FIXED_RESEARCH_FAMILY_PIN_MISMATCH'\n",1)
    return versions[0],{"contract.py":c,"research_experiment.py":e,"batch_worker.py":b}
