"""Run one fixed mock experiment through fresh CLI subprocesses, write aggregate-only receipt."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

BASE=Path(__file__).resolve().parent
DB=BASE/"c_mock_demo.sqlite"
OUT=BASE/"c-mock-actual-receipt.json"
CMD=[sys.executable,"-B",str(BASE/"c_mock.py")]
def call(*args,expected=0):
    x=subprocess.run(CMD+list(map(str,args)),capture_output=True,text=True)
    if x.returncode!=expected:raise RuntimeError(f"fixture exit mismatch: {x.returncode} != {expected}")
    return json.loads(x.stdout) if expected==0 else {"exit_code":x.returncode}
def step(name,*args,expected=0):return call("step",DB,name,*args,expected=expected)
def state():return call("reconcile",DB)
def sha(path):
    with open(path,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def main():
    if OUT.exists() or DB.exists():raise FileExistsError("refuse existing fixture receipt/database")
    call("init",DB); initial=state()
    step("admit-a")
    before=state()
    pre=step("fill-a-1","--fixture-fault","precommit",expected=72)
    recovered=state();assert before==recovered
    step("fill-a-1");one=state()
    repeat=step("fill-a-1");assert repeat["status"]=="REPLAY_NO_NEW_EFFECT" and one==state()
    conflict=step("conflict-fill-a-1",expected=2);assert one==state()
    assert step("admit-over-limit")["status"]=="REFUSED_FIXTURE_EXPOSURE"
    step("admit-b")
    post=step("fill-a-2","--fixture-fault","postcommit",expected=71)
    committed=state()
    assert step("fill-a-2")["status"]=="REPLAY_NO_NEW_EFFECT" and committed==state()
    step("stop");at_stop=state()
    assert at_stop["open_mock_orders"]==1 and at_stop["halted"]
    assert step("admit-after-stop")["status"]=="REFUSED_STOPPED"
    assert step("late-fill-b")["status"]=="PARTIAL"
    late=state()
    assert late["mock_cash_units"]==at_stop["mock_cash_units"]-26 and late["halted"]
    assert step("late-fill-b")["status"]=="REPLAY_NO_NEW_EFFECT" and late==state()
    step("cancel-b");final=state()
    assert final["committed_events"]==9 and final["ledger_effects"]==3
    assert final["open_mock_orders"]==0 and final["mock_cash_units"]==872 and final["mock_coupon_units"]==5
    tests=subprocess.run([sys.executable,"-B",str(BASE/"test_c_mock.py")],capture_output=True,text=True)
    if tests.returncode or "Ran 11 tests" not in tests.stderr:raise RuntimeError("test failure")
    receipt={
      "status":"SCOPED_ACTUAL_FIXED_STAGE_C_MOCK_PASS",
      "scope":"isolated no-funds deterministic fixture only; not production execution, not acceptance or authorization",
      "source_refs":{
        "runtime_ref":"e3e6189cb576e7911f56f1284d20f56cdc0faa82",
        "runtime_cli_blob":"51af94985b96c0a99a2e581a6f97fc71945a506c",
        "runtime_task_store_blob":"868a8a719e8a64913e8d3cde4990d9160f7e1948",
        "runtime_worker_blob":"560e5a953aa7bb3716188ae690dfb0ee6e7bb128",
        "runtime_virtual_control_blob":"bb8a95e7113a2f09b6a13bc1df1676691578f039",
        "runtime_virtual_contract_blob":"9273abeac007bf59aa13cb75f059b72d1410710c",
        "runtime_ledger_projection_blob":"8b6af8b3bcdaef455ef3784b2f8ce051f16d6eaa",
        "P1_C_R1":"37558eb29da09331ecf1580885f7510af0a5f03e"
      },
      "reuse":"Only prior exact integer/accounting, identity separation, transaction/replay and independent oracle principles; native FR032 preserved, no new matcher/strategy, no A/B imports or DB mutation.",
      "actual_cli":{"initial":initial,"precommit_exit":pre,"precommit_reconciliation_unchanged":before==recovered,
        "first_fill":one,"repeat_no_effect":True,"conflicting_event":conflict,
        "postcommit_ack_exit":post,"postcommit_reopened":committed,"postcommit_replay_no_effect":True,
        "at_stop":at_stop,"new_admission_after_stop":"REFUSED_STOPPED","late_existing_mock_fill":late,
        "final":final,"late_duplicate_no_effect":True},
      "independent_tests":{"actual_tests_passed":11,"duplicate_two_process":"one commit, one replay",
        "reconciliation_mismatch":"HOLD, no repair","read_only_abort_on_foreign_DB":"synthetic wrong identity denied unchanged",
        "integer_balance_oracle":"1000 - (25+1) - (75+1) - (25+1) = 872; 1+3+1 = 5; synthetic fees 3",
        "stop_counterexample":"Stop rejects new admission, does not mean orders cancelled. Existing B order remains open, late confirmed mock partial effect settles, explicit cancel closes remaining quantity."},
      "code_sha256":sha(BASE/"c_mock.py"),"tests_sha256":sha(BASE/"test_c_mock.py"),
      "demo_sha256":sha(BASE/"run_demo.py"),"local_fixture_db_sha256":sha(DB),
      "fixture_db_permission":oct(DB.stat().st_mode&0o777),
      "known_limits":["fixed single artificial asset and enumerated scenario; no arbitrary execution contracts",
       "no actual external response, disconnect, network partition, credential or authorization testing",
       "local SQLite transaction recovery only, no hardware power-loss or cross-node authority",
       "literal fixed oracle is not production reconciliation, no exchange rules, real account state, market risk or actual costs",
       "late fills after all realistic venue states, discrepancy handling, reconciliation policy, safety stops and stable runtime still require separate future independently scoped engineering",
       "tests do not establish C readiness or permit actual execution"],
      "real_orders":0,"real_funds":False,"network_market_requests":0,"real_account_access":False,
      "new_strategy_search":False,"frozen_OOS_read":False,"new_costs":False,
      "stage_A_acceptance_unchanged":True,"stage_B_acceptance_unchanged":True,"stage_C_actual_live_authorization":False}
    with OUT.open("x") as f:json.dump(receipt,f,indent=2,sort_keys=True);f.write("\n")
    print(json.dumps({"status":receipt["status"],"final":final,"actual_tests":11,"receipt_sha256":sha(OUT),
        "code_sha256":receipt["code_sha256"],"test_sha256":receipt["tests_sha256"],"demo_sha256":receipt["demo_sha256"]},sort_keys=True))

if __name__=="__main__":main()
