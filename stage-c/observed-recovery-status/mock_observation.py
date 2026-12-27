"""Read existing fixed synthetic C reports; no writes, new state machine or authority."""
from pathlib import Path
import argparse
from contextlib import closing
import hashlib
import json
import subprocess
import sqlite3
import sys

PINS = {
    "mock/c_mock.py":"4ca5ce8fb8112dfebe53bd5b2f4da03e376c1dbb3ee54a68440fefa9c15c876e",
    "mock-unknown/unknown_mock.py":"d3b05d15094bb16a8b11b6966c1b677ce09bf3638c79aa8afc31b04d85fabc46",
    "ledger-binding/bound_ledger.py":"2aaf1bb57db7d82322ea7a941d4e6f2f20e544c104687eedba37fbddd3340ee7",
    "ledger-binding/ledger_mock.py":"9e88537649792af8b210432e23c29a23bc62a803d20102b6e4c1b5492ca5992d",
    "ledger-binding/ledger_oracle.py":"dff91a1b398769d66a5a10044ae548fdaf97b9d2bbf1cf880d85623e98b623c1",
    "ledger-binding/mock_contract.py":"3c2fd7bc7daff9433052d0eac07c876fcf4d07f8bda07fe55d4b9c2e25489af0",
}
REORDER_PIN = '544c5632760cffbc1839edb6df891f02d029c0461fa6700b491048844637d356'
REORDER_SCOPE = 'STAGE_C_FIXED_SYNTHETIC_OBSERVATION_RECOVERY_ONLY'
REORDER_REF = 'f10d30cd1aa47d0dc1c0bd0224d976a90c11f378'
SPECS = {
    "fixed_execution":("mock/c_mock.py", "STAGE_C_ISOLATED_FIXED_MOCK_NO_FUNDS", ("MOCK_RECONCILED_SCOPED",), ("committed_events","ledger_effects","mock_cash_units","mock_coupon_units","halted","open_mock_orders","synthetic_fee_units")),
    "fixed_unknown":("mock-unknown/unknown_mock.py","STAGE_C_FIXED_UNKNOWN_MOCK_NOT_EXTERNAL_EXECUTION",("MOCK_RECONCILED_SCOPED","MOCK_UNKNOWN_HOLD"),("events","phase","unknown","mock_cash_units","mock_holding_units","unresolved_quantity","conservative_cash_reserve","available_mock_cash","ledger_effects","synthetic_fee_units")),
    "bound_artificial_ledger":("ledger-binding/bound_ledger.py","STAGE_C_FIXED_ARTIFICIAL_LEDGER_SOURCE_BINDING",("BOUND_RECONCILED_SYNTHETIC",),("source_facts","confirmed_links","ledger_events","posting_rows","historical_unknown_facts","unresolved_unknown_facts","balanced_by_unit","balances")),
}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def pins_match(root):
    try:
        return all(sha(root/name)==digest for name,digest in PINS.items())
    except OSError:
        return False

def fingerprint(path):
    # This entry is for closed local artificial snapshots, not running DBs.
    if not path.is_file() or path.stat().st_size>4*1024*1024:
        raise ValueError("SNAPSHOT_MISSING_OR_UNSUPPORTED")
    if any(Path(str(path)+ext).exists() for ext in ("-wal","-shm","-journal")):
        raise ValueError("SNAPSHOT_NOT_CLOSED")
    return sha(path)

def is_observed_snapshot(path):
    # Detect the added fixed observation table; no data/schema mutation.
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='observed_fixed_facts'").fetchone() is not None

def partition(root,key,path,reorder_adapter=None):
    script,scope,allowed,fields=SPECS[key]
    try:
        initial=fingerprint(path)
    except (OSError,ValueError):
        return {"status":"HOLD","reason":"SNAPSHOT_MISSING_OR_NOT_CLOSED"}
    cmd=[sys.executable,"-E","-s","-B",str(root/script)]
    action="reconcile";recovery=None
    try:
        if key=="fixed_unknown":
            observed=is_observed_snapshot(path)
            if observed and reorder_adapter is None:
                return {"status":"HOLD","reason":"OBSERVATION_RECONCILIATION_REQUIRED"}
            if reorder_adapter is not None:
                # This explicit source never downgrades to the base reconcile.
                if not reorder_adapter.is_file() or sha(reorder_adapter)!=REORDER_PIN:
                    return {"status":"HOLD","reason":"OBSERVATION_ADAPTER_PIN_MISMATCH"}
                if not observed:
                    return {"status":"HOLD","reason":"OBSERVATION_STORE_REQUIRED"}
                cmd=[sys.executable,"-E","-s","-B",str(reorder_adapter),"--archive-root",str(root)]
                action="report"
            else:
                cmd.extend(["--base",str(root/"mock/c_mock.py")])
        result=subprocess.run(cmd+[action,str(path)],capture_output=True,text=True,timeout=15)
        if fingerprint(path)!=initial:
            return {"status":"HOLD","reason":"SNAPSHOT_CHANGED"}
        if result.returncode:
            return {"status":"HOLD","reason":"EXISTING_RECONCILIATION_REFUSED"}
        value=json.loads(result.stdout)
        if action=="report":
            if sha(reorder_adapter)!=REORDER_PIN:
                return {"status":"HOLD","reason":"OBSERVATION_ADAPTER_PIN_CHANGED"}
            if (value["scope"]!=REORDER_SCOPE or value["status"] not in
                ("HOLD_UNRESOLVED_MOCK","RECONCILED_FIXED_MOCK_ONLY") or
                value["real_orders"]!=0 or value["real_funds"] is not False or value["external_dispatches"]!=0):
                raise ValueError("OBSERVATION_SCOPE")
            state=value["original_state"]
            if (value["status"]=="HOLD_UNRESOLVED_MOCK") != (state["unknown"] is True):
                raise ValueError("OBSERVATION_STATUS")
            recovery={k:value[k] for k in ("scope","status","observation_order","observed_count","applied_count","observations","next_ready")}
            recovery.update({"adapter_sha256":REORDER_PIN,"source_archive_ref":REORDER_REF,
                             "observation_at":"UNKNOWN","source_clock":"FIXED_LOGICAL_ARRIVAL_ORDER_NOT_TIME"})
            value=state
        if (value["scope"]!=scope or value["status"] not in allowed or
            type(value["real_orders"]) is not int or value["real_orders"]!=0 or value["real_funds"] is not False or
            value.get("external_dispatches",0)!=0):
            raise ValueError("SCOPE")
        state={f:value[f] for f in fields}
        unresolved=(key=="fixed_unknown" and state["unknown"] is True or
                    key=="bound_artificial_ledger" and state["unresolved_unknown_facts"]>0)
        out={"status":"CONSISTENT_UNRESOLVED_HOLD" if unresolved else "CONSISTENT_SCOPED",
                "scope":scope,"existing_status":value["status"],"snapshot_sha256":initial,
                "observations":state}
        if recovery is not None:out["observed_recovery"]=recovery
        return out
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,subprocess.SubprocessError):
        return {"status":"HOLD","reason":"EXISTING_RECONCILIATION_UNAVAILABLE"}

def report(root,paths,reorder_adapter=None):
    root=root.resolve()
    if not pins_match(root):
        parts={k:{"status":"HOLD","reason":"FIXED_SOURCE_PIN_MISMATCH"} for k in SPECS}
    else:
        parts={}
        for k,path in zip(SPECS,paths):
            parts[k]=partition(root,k,path.resolve(),reorder_adapter)
        if not pins_match(root):
            parts={k:{"status":"HOLD","reason":"FIXED_SOURCE_PIN_CHANGED"} for k in SPECS}
    ok=all(p["status"]=="CONSISTENT_SCOPED" for p in parts.values())
    return {"scope":"STAGE_C_READ_ONLY_FIXED_SYNTHETIC_PARTITIONS",
            "status":"RECONCILED_PARTITIONS_ONLY" if ok else "HOLD",
            "partitions":parts,"snapshot_boundary":"SEQUENTIAL_INDEPENDENT_CLOSED_LOCAL_FIXTURES",
            "combined_account":False,"cross_partition_reconciliation":False,
            "automatic_repair":False,"recovery_authorized":False,
            "source_archive_ref":"fada80c76b34a74dcd3cdc446c16af185439e31e",
            "real_orders":0,"real_funds":False,"external_dispatches":0}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive-root",type=Path,required=True,help="Stage C directory at fixed source ref")
    p.add_argument("--observed-recovery-adapter",type=Path,help="Exact previously fixed reorder_adapter.py, only for the fixed-unknown partition")
    for k in SPECS:p.add_argument("--"+k.replace("_","-"),type=Path,required=True)
    a=p.parse_args()
    value=report(a.archive_root,[getattr(a,k) for k in SPECS],a.observed_recovery_adapter.resolve() if a.observed_recovery_adapter else None)
    print(json.dumps(value,sort_keys=True))
    return 0 if value["status"]=="RECONCILED_PARTITIONS_ONLY" else 2

if __name__=="__main__":raise SystemExit(main())
