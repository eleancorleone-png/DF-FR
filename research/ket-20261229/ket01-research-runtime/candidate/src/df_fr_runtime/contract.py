"""Single admission contract for the W0 synthetic run path.
No market fetch, executable strategy, model, credential or historic input access.
Future adapters cannot be selected through configuration until implemented and reviewed.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
import re
from typing import Any

class ContractError(ValueError):
    pass

SCHEMA = "df-fr/runspec/v0.1"
LIMIT_ROWS = 1024
LIMIT_BYTES = 131072
_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}\Z")
_HASH = re.compile(r"[a-f0-9]{64}\Z")
_TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\Z")

def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")

def digest(value: Any) -> str:
    return sha256(canonical(value)).hexdigest()

def _fail(reason: str) -> None:
    raise ContractError(reason)

def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            _fail("DUPLICATE_KEY")
        result[key] = value
    return result

def _fields(obj, expected, reason):
    if type(obj) is not dict or set(obj) != set(expected):
        _fail(reason)

def _id(x, reason):
    if not isinstance(x, str) or not _ID.fullmatch(x):
        _fail(reason)
    return x

def _utc(x, reason):
    if not isinstance(x, str) or not _TIME.fullmatch(x):
        _fail(reason)
    try:
        return datetime.strptime(x, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        _fail(reason)

def _integer(x, lo, hi, reason):
    if type(x) is not int or not lo <= x <= hi:
        _fail(reason)
    return x

@dataclass(frozen=True)
class Row:
    event_time: str
    available_time: str
    value: int

@dataclass(frozen=True)
class RunSpec:
    experiment_id: str
    run_id: str
    branch: str
    source_id: str
    source_sha256: str
    market_id: str
    timeframe_seconds: int
    decision_at: str
    window_start: str
    window_end: str
    source_effective_at: str
    max_rows: int
    seed: int
    rows: tuple[Row, ...]
    spec_sha256: str

    def plan(self):
        return {"schema":"df-fr/run-plan/v0.1", "experiment_id":self.experiment_id, "run_id":self.run_id, "branch":self.branch,
                "spec_sha256":self.spec_sha256,"source_id":self.source_id,
                "source_sha256":self.source_sha256,"market_id":self.market_id,
                "timeframe_seconds":self.timeframe_seconds,"decision_at":self.decision_at,
                "seed":self.seed,"row_count":len(self.rows),"window_start":self.window_start,
                "window_end":self.window_end,"source_effective_at":self.source_effective_at,
                "rule_version":"fixture-v1","strategy_version":"NOT_APPLICABLE",
                "feature_version":"NOT_APPLICABLE","model_version":"NOT_APPLICABLE",
                "state_version":"NOT_APPLICABLE","accounting_policy":"NOT_APPLICABLE",
                "capital_minor_units":0,"currency":"NONE","max_rows":self.max_rows,"max_workers":1,
                "scope":"SYNTHETIC_W0","adapter":"synthetic_receipt_v1",
                "qualification":"NOT_EVALUATED","real_orders":0}

def parse(payload: bytes) -> RunSpec:
    if len(payload) > LIMIT_BYTES:
        _fail("CONFIG_TOO_LARGE")
    try:
        obj = json.loads(payload.decode("utf-8"), object_pairs_hook=_pairs,
                         parse_constant=lambda _: _fail("NONFINITE_JSON"))
    except ContractError:
        raise
    except (ValueError, UnicodeError, RecursionError):
        _fail("INVALID_JSON")
    if type(obj) is dict and obj.get('schema')=='df-fr/synthetic-virtual-match-fixture-spec/v0.1':
        from .match_fixture import parse_obj
        return parse_obj(obj)
    if type(obj) is dict and obj.get('schema') in ('df-fr/typed-pressure-rank-batch-prepare-spec/v0.2','df-fr/typed-pressure-rank-batch-child-spec/v0.2'):
        from .typed_rank_batch_contract import parse_obj
        return parse_obj(obj)
    if type(obj) is dict and obj.get('schema') in ('df-fr/typed-pressure-rank-prepare-spec/v0.1','df-fr/typed-pressure-rank-native-child-spec/v0.1'):
        from .typed_rank_contract import parse_obj
        return parse_obj(obj)
    if type(obj) is dict and obj.get('schema') in ('df-fr/fixed-catalog-contract-fixture-spec/v0.1','df-fr/fixed-catalog-scale-family-spec/v0.1','df-fr/fixed-catalog-mature-feedback-spec/v0.1','df-fr/fixed-catalog-mature-feedback-child-spec/v0.1'):
        from .research_catalog import parse_obj
        return parse_obj(obj)
    if type(obj) is dict and obj.get('schema')=='df-fr/fixed-active-mechanism-probe-spec/v0.1':
        from .research_experiment import _verify_fixed_added_family
        _verify_fixed_added_family('active_probe.py')
        from .active_probe import parse_obj
        return parse_obj(obj)
    if type(obj) is dict and obj.get('schema')=='df-fr/f01-fixed-pit25-transfer-spec/v0.1':
        from .research_experiment import _verify_fixed_added_family
        _verify_fixed_added_family('f01_transfer.py')
        from .f01_transfer import parse_obj
        return parse_obj(obj)
    if type(obj) is dict and obj.get('schema')=='df-fr/synthetic-portfolio-target-expression/v0.1':
        from .research_experiment import _verify_fixed_added_family
        _verify_fixed_added_family('portfolio_target.py')
        from .portfolio_target import parse_obj
        return parse_obj(obj)
    if type(obj) is dict and obj.get('schema')=='df-fr/fixed-faber-transfer-spec/v0.1':
        from .research_experiment import _verify_fixed_added_family
        _verify_fixed_added_family('faber_fixed.py')
        from .faber_fixed import parse_obj
        return parse_obj(obj)
    if type(obj) is dict and obj.get('schema')=='df-fr/fixed-ebr05-reference-state-spec/v0.1':
        from .research_experiment import _verify_fixed_added_family
        _verify_fixed_added_family('ebr05_fixed.py')
        from .ebr05_fixed import parse_obj
        return parse_obj(obj)
    if type(obj) is dict and obj.get('schema')=='df-fr/fixed-reference-donor-selection-spec/v0.1':
        from .research_experiment import _verify_fixed_added_family
        _verify_fixed_added_family('reference_donor.py')
        from .reference_donor import parse_obj
        return parse_obj(obj)
    if type(obj) is dict and obj.get('schema')=='df-fr/fixed-synthetic-research-experiment-spec/v0.1':
        from .research_experiment import parse_obj
        return parse_obj(obj)
    if type(obj) is dict and obj.get('schema')=='df-fr/fixed-research-evidence-spec/v0.1':
        from .research_evidence import parse_obj
        return parse_obj(obj)
    if type(obj) is dict and obj.get('schema')=='df-fr/fixed-fast-proxy-spec/v0.1':
        from .fast_contract import parse_obj
        return parse_obj(obj)
    if type(obj) is dict and obj.get('schema')=='df-fr/fixed-virtual-control-spec/v0.1':
        from .virtual_contract import parse_obj
        return parse_obj(obj)
    if type(obj) is dict and obj.get('schema')=='df-fr/native-observe-spec/v0.1':
        from .native_contract import parse_obj
        return parse_obj(obj)
    _fields(obj, ("schema","experiment_id","run_id","branch","scope","adapter","source","market","window","decision_at","strategy","accounting","budget","seed","rows"), "RUNSPEC_FIELDS")
    if obj["schema"] != SCHEMA:
        _fail("SCHEMA_UNSUPPORTED")
    if obj["scope"] != "synthetic_fixture":
        _fail("SCOPE_NOT_ENABLED")
    if obj["adapter"] != "synthetic_receipt_v1":
        _fail("ADAPTER_NOT_ENABLED")
    experiment_id = _id(obj["experiment_id"], "INVALID_EXPERIMENT_ID")
    run_id = _id(obj["run_id"], "INVALID_RUN_ID")
    if obj["branch"] not in ("A", "B"):
        _fail("BRANCH_NOT_ENABLED")
    source = obj["source"]
    _fields(source, ("id","sha256","classification","effective_at"), "SOURCE_FIELDS")
    source_id = _id(source["id"], "INVALID_SOURCE_ID")
    if source["classification"] != "SYNTHETIC_FIXTURE":
        _fail("SOURCE_NOT_ENABLED")
    if not isinstance(source["sha256"], str) or not _HASH.fullmatch(source["sha256"]):
        _fail("INVALID_SOURCE_HASH")
    market = obj["market"]
    _fields(market, ("id","timeframe_seconds","rule_version"), "MARKET_FIELDS")
    market_id = _id(market["id"], "INVALID_MARKET_ID")
    if not market_id.startswith("SYNTHETIC."):
        _fail("MARKET_NOT_ENABLED")
    if market["rule_version"] != "fixture-v1":
        _fail("RULE_NOT_ENABLED")
    seconds = _integer(market["timeframe_seconds"], 60, 86400, "INVALID_TIMEFRAME")
    decision = _utc(obj["decision_at"], "INVALID_DECISION_TIME")
    effective = _utc(source["effective_at"], "INVALID_EFFECTIVE_TIME")
    window = obj["window"]
    _fields(window, ("start","end"), "WINDOW_FIELDS")
    start = _utc(window["start"], "INVALID_WINDOW_START")
    end = _utc(window["end"], "INVALID_WINDOW_END")
    if not start < end <= decision or effective > start:
        _fail("INVALID_WINDOW_OR_EFFECTIVE_TIME")
    strategy = obj["strategy"]
    _fields(strategy, ("id","version","feature_version","model_version","state_version"), "STRATEGY_FIELDS")
    if any(v != "NOT_APPLICABLE" for v in strategy.values()):
        _fail("STRATEGY_NOT_ENABLED")
    accounting = obj["accounting"]
    _fields(accounting, ("capital_minor_units","currency","policy_version"), "ACCOUNTING_FIELDS")
    _integer(accounting["capital_minor_units"], 0, 0, "ACCOUNTING_NOT_ENABLED")
    if accounting["currency"] != "NONE" or accounting["policy_version"] != "NOT_APPLICABLE":
        _fail("ACCOUNTING_NOT_ENABLED")
    budget = obj["budget"]
    _fields(budget, ("max_rows","max_workers"), "BUDGET_FIELDS")
    max_rows = _integer(budget["max_rows"], 1, LIMIT_ROWS, "INVALID_ROW_BUDGET")
    _integer(budget["max_workers"], 1, 1, "INVALID_WORKER_BUDGET")
    seed = _integer(obj["seed"], 0, 2**32 - 1, "INVALID_SEED")
    rows = obj["rows"]
    if type(rows) is not list or not 1 <= len(rows) <= max_rows:
        _fail("INVALID_ROW_COUNT")
    previous = None
    parsed = []
    for row in rows:
        _fields(row, ("event_time","available_time","value"), "ROW_FIELDS")
        event = _utc(row["event_time"], "INVALID_EVENT_TIME")
        available = _utc(row["available_time"], "INVALID_AVAILABLE_TIME")
        if not start <= event < end:
            _fail("EVENT_OUTSIDE_WINDOW")
        if event > available:
            _fail("AVAILABILITY_BEFORE_EVENT")
        if available > decision:
            _fail("OBSERVATION_NOT_AVAILABLE")
        if previous is not None and (event-previous).total_seconds() < seconds:
            _fail("NONMONOTONIC_OR_SUBTIMEFRAME")
        previous = event
        value = _integer(row["value"], -10**12, 10**12, "INVALID_FIXTURE_VALUE")
        parsed.append(Row(row["event_time"], row["available_time"], value))
    if digest(rows) != source["sha256"]:
        _fail("SOURCE_HASH_MISMATCH")
    return RunSpec(experiment_id, run_id, obj["branch"], source_id, source["sha256"], market_id, seconds,
                   obj["decision_at"], window["start"], window["end"], source["effective_at"],
                   max_rows, seed, tuple(parsed), digest(obj))
