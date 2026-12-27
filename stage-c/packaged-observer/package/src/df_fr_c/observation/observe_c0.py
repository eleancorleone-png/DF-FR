"""Fixed C0 closed synthetic snapshot read-side composition, no write/dispatch."""
from datetime import datetime, timezone
from pathlib import Path
import argparse
import hashlib
import json
import runpy
import subprocess
import time

LEGACY_PIN = "d2b01491af41b106f9fbfba88bf35e75931495d0bbe932032f4f9c4406f282c6"
C0_REF = "fd912c579a02384c257b7ca369502c7bc147a7a2"
SCOPE = "STAGE_C_FIXED_ARTIFICIAL_EXECUTION_EFFECT_PROFILE_ONLY"
PACKAGE_PINS = {
    "__init__.py": "7636852efef05ff990a677fc9b9bfac875082420f38e0f69377d73f697ff12ea",
    "bound_ledger.py": "e2abcb49265fe0cd6921f4c7603e361c9c7c9207419eed053f45f94d44ff0e7b",
    "effect_oracle.py": "df7f154879039cb4922dd20e3715cfc33f73dc485e547a08fa3124658db01ca7",
    "effect_profile.py": "1717879bd9b1bc37945daad5150a9ed6f4b2108beb95d028a95ec239a0953c04",
    "ledger_mock.py": "16b78f3e2f9a31d489dbe91f4f1a7fcfa6ab97e64eb4b540e28041c7070883c2",
    "ledger_oracle.py": "dff91a1b398769d66a5a10044ae548fdaf97b9d2bbf1cf880d85623e98b623c1",
    "mock_contract.py": "96b4ee9ef9b5a284a20591924aaf6415f7ef8457633220974cf50f347b2db436",
}
# The observer uses the already installed C0 transaction/audit, not a second ledger.
CHILD = '''
import hashlib, importlib.metadata as md, json, pathlib, sys
try:
    dist = md.distribution("df-fr-c-mock")
    assert dist.version == "0.1.1" and not dist.requires
    assert sys.prefix != sys.base_prefix
    pins = json.loads(sys.argv[2])
    root = pathlib.Path(dist.locate_file("df_fr_c")).resolve()
    assert root.is_relative_to(pathlib.Path(sys.prefix).resolve())
    assert {p.name for p in root.glob("*.py")} == set(pins)
    assert all(hashlib.sha256((root / n).read_bytes()).hexdigest() == h for n,h in pins.items())
    from df_fr_c import effect_profile
    assert pathlib.Path(effect_profile.__file__).resolve() == root / "effect_profile.py"
    result = effect_profile.reconcile(pathlib.Path(sys.argv[1]))
    assert all(hashlib.sha256((root / n).read_bytes()).hexdigest() == h for n,h in pins.items())
    print(json.dumps(result,sort_keys=True,allow_nan=False))
except Exception:
    print('{"status":"REFUSED"}')
    sys.exit(2)
'''
FIELDS = ("source_facts","ledger_events","posting_rows","cash_paper_ticks",
          "holding_coupon_ticks","remaining_coupon_ticks","reserve_paper_ticks",
          "available_paper_ticks","fee_paper_ticks","balanced_by_unit")
def utc():
    return datetime.now(timezone.utc)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def snapshot(path):
    # Existing contract observes only closed, bounded local fixed artificial DBs.
    if not path.is_file() or path.stat().st_size > 4*1024*1024:
        raise ValueError("SNAPSHOT_MISSING_OR_UNSUPPORTED")
    if any(Path(str(path)+ext).exists() for ext in ("-wal","-shm","-journal")):
        raise ValueError("SNAPSHOT_NOT_CLOSED")
    return sha(path)

def hold(reason):
    # Never retain numeric observations when source/observer is unverified.
    return {"status":"HOLD","reason":reason,"source_fact_time":"UNKNOWN",
            "execution_state":"UNKNOWN","execution_authorized":False,
            "observer_state":"NO_VALID_SAMPLE"}

def observe(python, db, expected):
    start = time.monotonic()
    try:
        before = snapshot(db)
        if before != expected:
            return hold("SNAPSHOT_PIN_MISMATCH")
        result = subprocess.run([str(python),"-I","-B","-c",CHILD,str(db),
                        json.dumps(PACKAGE_PINS)],capture_output=True,text=True,timeout=15)
        if snapshot(db) != before:
            return hold("SNAPSHOT_CHANGED")
        if result.returncode:
            return hold("INSTALLED_C0_RECONCILIATION_REFUSED")
        v = json.loads(result.stdout)
        if (v["scope"] != SCOPE or v["status"] != "RECONCILED_FIXED_PROFILE_ONLY"
            or type(v["real_orders"]) is not int or v["real_orders"] != 0
            or v["real_funds"] is not False or type(v["external_dispatches"]) is not int
            or v["external_dispatches"] != 0):
            raise ValueError("SCOPE")
        if any(type(v[k]) is not int or v[k]<0 for k in FIELDS[:-1]):
            raise ValueError("COUNTS")
        if v["balanced_by_unit"] != {"PAPER":0,"COUPON":0,"STAMP":0}:
            raise ValueError("BALANCE")
        if v["available_paper_ticks"] != v["cash_paper_ticks"]-v["reserve_paper_ticks"]:
            raise ValueError("RESERVE")
        return {"status":"CONSISTENT_SCOPED","scope":SCOPE,"source_archive_ref":C0_REF,
                "source_version":"0.1.0","source_sha256":before,
                "reconcile_scope":v["status"],"source_fact_time":"UNKNOWN",
                "snapshot_boundary":"CLOSED_LOCAL_FIXED_SYNTHETIC_DB",
                "observer_state":"SAMPLE_COMPLETED_ONLY","observer_read_at":utc().isoformat(),
                "observer_elapsed_ms":round((time.monotonic()-start)*1000),
                "execution_state":"UNKNOWN","execution_authorized":False,
                "observations":{k:v[k] for k in FIELDS},"real_orders":0,
                "real_funds":False,"external_dispatches":0}
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError):
        return hold("C0_OBSERVATION_UNAVAILABLE")

def read_side(sample, now=None):
    # This is a local consumer clock only; it cannot establish source freshness.
    if sample["status"] != "CONSISTENT_SCOPED":
        return sample
    try:
        read_at=datetime.fromisoformat(sample["observer_read_at"])
        age=((now or utc())-read_at).total_seconds()
        if not 0 <= age <= 60:
            return hold("OBSERVER_SAMPLE_STALE_OR_CLOCK_CONFLICT")
        return {**sample,"sample_age_seconds":age,
                "source_currentness":"UNKNOWN","observer_process_alive":"UNKNOWN"}
    except (KeyError,ValueError,TypeError,OverflowError):
        return hold("OBSERVER_CLOCK_UNKNOWN")

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--legacy-observer",required=True,type=Path)
    p.add_argument("--archive-root",required=True,type=Path)
    p.add_argument("--observed-recovery-adapter",type=Path)
    for x in ("fixed-execution","fixed-unknown","bound-artificial-ledger"):
        p.add_argument("--"+x,required=True,type=Path)
    p.add_argument("--effect-python",type=Path)
    p.add_argument("--effect-db",type=Path)
    p.add_argument("--effect-sha256")
    a=p.parse_args(argv)
    opts=(a.effect_python,a.effect_db,a.effect_sha256)
    if any(x is not None for x in opts) and not all(x is not None for x in opts):
        p.error("all effect options required")
    if sha(a.legacy_observer) != LEGACY_PIN:
        print(json.dumps({"status":"HOLD","reason":"LEGACY_OBSERVER_PIN_MISMATCH"},sort_keys=True))
        return 2
    legacy=runpy.run_path(str(a.legacy_observer))
    paths=[a.fixed_execution,a.fixed_unknown,a.bound_artificial_ledger]
    value=legacy["report"](a.archive_root,paths,a.observed_recovery_adapter)
    if sha(a.legacy_observer) != LEGACY_PIN:
        print(json.dumps({"status":"HOLD","reason":"LEGACY_OBSERVER_PIN_CHANGED"},sort_keys=True))
        return 2
    if all(x is not None for x in opts):
        effect=read_side(observe(a.effect_python.absolute(),a.effect_db.resolve(),a.effect_sha256))
        value["partitions"]["fixed_c0_effect"]=effect
        value["scope"]="STAGE_C_READ_ONLY_FIXED_SYNTHETIC_PARTITIONS_WITH_C0"
        value["snapshot_boundary"]="SEQUENTIAL_INDEPENDENT_CLOSED_LOCAL_FIXTURES"
        if effect["status"]!="CONSISTENT_SCOPED":
            value["status"]="HOLD"
    print(json.dumps(value,sort_keys=True))
    return 0 if value["status"]=="RECONCILED_PARTITIONS_ONLY" else 2
if __name__ == "__main__":
    raise SystemExit(main())
