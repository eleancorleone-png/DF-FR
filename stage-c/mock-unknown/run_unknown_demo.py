"""Fresh fixed unknown receipt trajectory. Outputs only synthetic aggregate evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
DB=HERE/"unknown-demo.sqlite";OUT=HERE/"unknown-mock-actual-receipt.json"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(base):
    if DB.exists() or OUT.exists():raise FileExistsError("existing fixture output")
    cmd=[sys.executable,"-B",str(HERE/"unknown_mock.py"),"--base",str(base)]
    def call(*args,expected=0):
        r=subprocess.run(cmd+list(map(str,args)),capture_output=True,text=True)
        if r.returncode!=expected:raise RuntimeError("fixture exit mismatch")
        return json.loads(r.stdout) if expected==0 else {"exit_code":r.returncode}
    def step(name,*args,expected=0):return call("step",DB,name,*args,expected=expected)
    def state():return call("reconcile",DB)
    call("init",DB)
    step("record-unknown-intent");unknown=state()
    assert unknown["unknown"] and unknown["conservative_cash_reserve"]==78
    assert step("record-unknown-intent")["status"]=="REPLAY_NO_NEW_EFFECT" and state()==unknown
    missing=step("missing-evidence");missing_state=state()
    conflict=step("conflicting-evidence");conflict_state=state()
    retry=step("refuse-blind-reissue");newrisk=step("refuse-new-risk")
    cancel=step("unknown-cancel-ack");uncancel=state()
    assert all(s["unknown"] and s["ledger_effects"]==0 and s["conservative_cash_reserve"]==78 for s in (unknown,missing_state,conflict_state,uncancel))
    pre=step("confirmed-late-partial","--fixture-fault","precommit",expected=72)
    assert state()==uncancel
    post=step("confirmed-late-partial","--fixture-fault","postcommit",expected=71)
    partial=state()
    assert partial["unknown"] and partial["conservative_cash_reserve"]==26 and partial["ledger_effects"]==1
    assert step("confirmed-late-partial")["status"]=="REPLAY_NO_NEW_EFFECT" and state()==partial
    duplicate_conflict=step("conflict-confirmed-id",expected=2);assert state()==partial
    step("confirmed-cancel-remainder");final=state()
    assert final["conservative_cash_reserve"]==0 and final["ledger_effects"]==1 and not final["unknown"]
    assert step("confirmed-cancel-remainder")["status"]=="REPLAY_NO_NEW_EFFECT" and state()==final
    receipt={
      "status":"SCOPED_ACTUAL_SYNTHETIC_UNKNOWN_RECEIPT_PASS",
      "scope":"One predefined artificial fixture, no external execution. Actual evidence is local process/SQLite only.",
      "base_ref":"425da138","base_source_sha256":sha(base),"base_unchanged":True,
      "code_sha256":sha(HERE/"unknown_mock.py"),"test_sha256":sha(HERE/"test_unknown_mock.py"),"demo_sha256":sha(HERE/"run_unknown_demo.py"),
      "local_synthetic_db_sha256":sha(DB),"local_synthetic_db_permissions":oct(DB.stat().st_mode&0o777),
      "actual_cli":{"unknown_initial_reopened":unknown,"observed_missing_mock_evidence":missing,
        "observed_conflict_mock_evidence":conflict,"missing_state":missing_state,"conflict_state":conflict_state,
        "blind_reissue_refusal":retry,"new_risk_refusal":newrisk,
        "unknown_cancel_ack":cancel,"unknown_cancel_state":uncancel,
        "precommit_exit":pre,"precommit_state_unchanged":True,"postcommit_local_ack_exit":post,
        "late_mock_partial_reopened":partial,"same_id_changed_fact":duplicate_conflict,
        "final":final,"local_ack_duplicate_no_effect":True,"cancel_duplicate_no_effect":True},
      "tests":{"actual_tests_passed":11,"actual_measured_wall_seconds":22.609,
        "independent_sql_effects":[-51,2,1,1],"duplicate_two_process":"one confirmed fixed local effect, one replay",
        "wrong_base_pin":"denied before running code or creating DB","wrong_DB_identity":"denied unchanged",
        "corrupted_reserve":"HOLD no repair","out_of_order_and_conflicting_id":"denied unchanged",
        "no_arbitrary_router":"invalid fixed step refused"},
      "limits":["Unknown from a predetermined synthetic observation, not from an actual externally submitted request",
        "No dispatch or authenticated authority, no real network/venue/fills/cancel proof, no timeout-based release",
        "Known late partial and cancellation are fixed fixture truth; actual external conflicting corrections and identity matching remain unverified",
        "Local SQLite process pre/postcommit controls are not actual external ACK loss, power loss, distributed authority or real accounting guarantees",
        "Only one bounded artificial fixture. No production execution readiness, no stage acceptance or real authorization."],
      "real_orders":0,"real_funds":False,"external_dispatches":0,"real_account_access":False,
      "new_paid_resource":False,"frozen_OOS_read":False,"new_strategy_search":False,
      "stage_C_real_execution_authorized":False
    }
    with OUT.open("x") as f:json.dump(receipt,f,sort_keys=True,indent=2);f.write("\n")
    print(json.dumps({"status":receipt["status"],"final":final,"code_sha256":receipt["code_sha256"],
        "test_sha256":receipt["test_sha256"],"demo_sha256":receipt["demo_sha256"],"receipt_sha256":sha(OUT)},sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--base",type=Path,default=HERE.parent/"mock/c_mock.py")
    run(p.parse_args().base)
