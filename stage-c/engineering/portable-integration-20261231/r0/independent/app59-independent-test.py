"""Offline APP59 process tests. Usage: python -I -B -S this.py ARTIFACTS RUN_PARENT."""
import argparse
import ast
import copy
import hashlib
from importlib import import_module
import json
import os
from pathlib import Path, PurePosixPath
import sqlite3
import stat
import subprocess
import sys
from tempfile import mkdtemp
from zipfile import ZipFile, is_zipfile


ARCHIVE_HASH = "733f5d1667cdef3b35638d9bd72b07c6e6177aab0ab499f3822b5a499bbc32e2"
SOURCE_HASH = "b41a88e9c4b917e451ffe75da02031a868fcc942dc1e44a02378799cb6ee4a85"
RUNTIME_FILES = {
    "__main__.py", "catalog_source.py", "fixtures.py", "instrument_preflight.py",
    "lifecycle.py", "local_storage.py", "provider_port.py", "receipts.py",
    "smoke.py", "spot_offline.py", "df_fr_c/__init__.py",
    "df_fr_c/ledger_mock.py", "df_fr_c/ledger_oracle.py", "df_fr_c/mock_contract.py",
}
GUARD = """
import os, runpy, sys
from pathlib import Path
roots = [Path(sys.argv[1]).resolve(), Path(sys.argv[1]).resolve().parent,
         Path(sys.base_prefix).resolve(), Path.cwd()]
def offline(event, args):
    if event.startswith("socket.") or event in ("subprocess.Popen", "os.system"):
        raise RuntimeError("unexpected external I/O: " + event)
    if event == "open" and isinstance(args[0], (str, bytes)):
        path = Path(os.fsdecode(args[0])).resolve()
        if not any(path.is_relative_to(root) for root in roots):
            raise RuntimeError("unexpected file access: " + str(path))
    if event == "sqlite3.connect":
        database = os.fspath(args[0])
        valid = (database.startswith(Path.cwd().as_uri() + "/") if database.startswith("file:")
                 else Path(database).resolve().is_relative_to(Path.cwd()))
        if not valid:
            raise RuntimeError("unexpected SQLite path: " + database)
sys.addaudithook(offline)
sys.argv = sys.argv[1:]
"""
ENTRY = 'runpy.run_path(sys.argv[0], run_name="__main__")'
INTERRUPT_INIT = """
sys.path.insert(0, sys.argv[0])
import lifecycle
init = lifecycle.L._init_storage
def stop_after_schema(path, app):
    init(path, app)
    os._exit(74)
lifecycle.L._init_storage = stop_after_schema
lifecycle.main()
"""
INTERRUPT_RECEIPT = """
sys.path.insert(0, sys.argv[0])
import lifecycle
# The provider writer has opened the final path before it calls fdopen.
def stop_before_content(fd, mode, *args, **kwargs):
    if mode == "w":
        os._exit(74)
    raise RuntimeError("unexpected fdopen mode")
lifecycle.os.fdopen = stop_before_content
lifecycle.main()
"""
INTERRUPT_BUILD = """
from zipfile import ZipFile
writestr = ZipFile.writestr
def stop_after_entry(self, *args, **kwargs):
    writestr(self, *args, **kwargs)
    self.fp.flush()
    os._exit(74)
ZipFile.writestr = stop_after_entry
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def check(condition, detail):
    if not condition:
        raise AssertionError(detail)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract(archive_path, expected_hash, expected_names, destination):
    check(digest(archive_path) == expected_hash, f"unexpected digest: {archive_path.name}")
    with ZipFile(archive_path) as archive:
        members = archive.infolist()
        names = [member.filename for member in members]
        check(len({name.casefold() for name in names}) == len(names), "ZIP path collision")
        check(set(names) == expected_names, "unexpected ZIP members")
        for member in members:
            path = PurePosixPath(member.filename)
            check(path.as_posix() == member.filename and not path.is_absolute()
                  and all(p not in (".", "..") and ":" not in p and "\\" not in p
                          for p in path.parts)
                  and stat.S_ISREG(member.external_attr >> 16)
                  and not member.flag_bits & 1, f"unexpected ZIP entry: {member.filename}")
        check(archive.testzip() is None, "ZIP member CRC")
        destination.mkdir()
        archive.extractall(destination)
    return {name: digest(destination / name) for name in names}


def query(case, sql):
    with sqlite3.connect((case / "mock.sqlite").as_uri() + "?mode=ro", uri=True) as db:
        return db.execute(sql).fetchall()


def facts(case):
    return query(case, "SELECT * FROM source_facts ORDER BY seq")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts", type=Path)
    parser.add_argument("run_parent", type=Path)
    args = parser.parse_args()
    archives = args.artifacts.resolve()
    run = Path(mkdtemp(prefix="app59-independent-", dir=args.run_parent.resolve()))
    install = run / "installed"
    source = run / "source"
    cwd = run / "writable"
    cwd.mkdir()
    files_before = extract(archives / "df-fr-app59-offline.zip", ARCHIVE_HASH,
                           RUNTIME_FILES, install)
    source_hashes = extract(
        archives / "app59-integration-source.zip", SOURCE_HASH,
        {"app59-source/" + name for name in RUNTIME_FILES | {"build_portable.py", "controls.py"}},
        source,
    )
    check(all(source_hashes["app59-source/" + n] == h
              for n, h in files_before.items()), "source versus installed bytes")
    for name in RUNTIME_FILES:
        ast.parse((install / name).read_bytes(), filename=name, feature_version=(3, 8))
    env = {key: os.environ[key] for key in ("SystemRoot", "WINDIR") if key in os.environ}
    env.update(TEMP=str(cwd), TMP=str(cwd), TMPDIR=str(cwd))
    steps = []

    def process(arguments, code=0, *, stderr=""):
        result = subprocess.run([sys.executable, "-I", "-B", "-S", *map(str, arguments)],
                                cwd=cwd, env=env, capture_output=True, text=True, timeout=30)
        check(result.returncode == code and stderr in result.stderr
              and (stderr or not result.stderr),
              (list(map(str, arguments))[-4:], result.returncode, result.stdout, result.stderr))
        return result.stdout

    def cli(case, action, payload=None, *, code=0, fault="none", script=ENTRY):
        arguments = ["-c", GUARD + script, install, case, action, "--fault", fault]
        if payload is not None:
            arguments += ["--json", json.dumps(payload)]
        output = process(arguments, code)
        value = json.loads(output) if output else None
        if code == 2:
            check(value == {"status": "HOLD", "real_orders": 0}, (action, value))
        steps.append({"case": case.name, "action": action, "fault": fault, "exit": code})
        return value

    check("usage:" in process([install, "--help"]), "directory entry point")
    process(["-O", install, "--help"], 1, stderr="Run without Python optimization")
    smoke = json.loads(process([install, "selfcheck"]))
    check(smoke["status"] == "PASS_INSTALLED_APP59_OFFLINE_ONLY", "bundled selfcheck")
    builder = source / "app59-source" / "build_portable.py"
    rebuilds = []
    for filename in ("rebuilt-a.zip", "rebuilt-b.zip"):
        output = cwd / filename
        process(["-c", GUARD + ENTRY, builder, output])
        rebuilds.append(digest(output))
    check(rebuilds == [ARCHIVE_HASH, ARCHIVE_HASH], "two identical rebuilds")

    sys.path.insert(0, str(install))
    os.chdir(cwd)
    lifecycle = import_module("lifecycle")
    fixture = import_module("fixtures")
    lock_writer = import_module("local_storage").lock_writer

    def prepared(label, quantity):
        case = cwd / ("case-" + label)
        opening = cli(case, "init")
        check((opening["cash"], opening["holding"], opening["ledger_events"]) == (1000, 0, 2),
              "opening economics")
        request = fixture.target_request(1, lifecycle.Q, quantity)
        cli(case, "target", request, code=2)
        wrong_activation = {**lifecycle.ACTIVATION, "real_execution_authorized": True}
        cli(case, "activate", wrong_activation, code=2)
        check(facts(case) == [], "no facts after inactive and bad activation controls")
        cli(case, "activate", lifecycle.ACTIVATION)
        for field, value in (("control_revision", 2), ("mode", "RESEARCH_ONLY")):
            cli(case, "target", {**request, field: value}, code=2)
        wrong_grant = copy.deepcopy(request)
        wrong_grant["grant"]["source"] = "OTHER_SYNTHETIC_SOURCE"
        cli(case, "target", wrong_grant, code=2)
        check(len(facts(case)) == 1, "rejected targets did not mutate authority")
        intent = cli(case, "target", request)
        order = {"intent_id": intent["intent_id"]}
        cli(case, "prepare", order, code=2)
        cli(case, "send", order, code=2)
        proof = fixture.preflight_request(intent, order)
        wrong_account = copy.deepcopy(proof)
        wrong_account["account"]["canTrade"] = False
        wrong_account["source_hashes"]["account"] = lifecycle.sha(wrong_account["account"])
        cli(case, "instrument_preflight", wrong_account, code=2)
        committed = cli(case, "instrument_preflight", proof)
        committed_facts = facts(case)
        replay = cli(case, "instrument_preflight", proof)
        check(replay == committed["preflight_proof"] and replay.keys() != committed.keys()
              and facts(case) == committed_facts, "preflight replay has a different output shape")
        descriptor = cli(case, "prepare", order)
        check(descriptor["dispatch_allowed"] is False, "preparation must be inert")
        return case, order

    case, order = prepared("economic", 5)
    receipt = case / ("provider-" + order["intent_id"] + ".json")
    baseline = facts(case)
    with lock_writer(case / "writer.lock"):
        cli(case, "send", order, code=2)
    check(facts(case) == baseline and not receipt.exists(), "concurrent writer refused")
    cli(case, "send", order, code=72, fault="precommit")
    check(facts(case) == baseline and not receipt.exists(), "send rollback")
    cli(case, "send", order, code=73, fault="post_effect")
    pending = cli(case, "recover")
    check(pending["uncertain"] and pending["reserved_cash"] == 130 and receipt.is_file()
          and pending["local_send_attempt_count"] == 1, "recover after receipt publication")
    receipt_hash = digest(receipt)
    recovered = cli(case, "send", order)
    check(recovered["provider_status"] == "HOLD_ATTEMPT_ALREADY_RECORDED_NO_RESEND"
          and digest(receipt) == receipt_hash, "no repeat send")
    cli(case, "recover_provider", order)
    fill = fixture.execution_report(order["intent_id"], 21, "BUY", 5, "TRADE",
                                    "PARTIALLY_FILLED", last=2, cum=2, fee=1, trade=31)
    before_fill = facts(case)
    cli(case, "ingress", fill, code=72, fault="precommit")
    check(facts(case) == before_fill and query(case, "SELECT count(*) FROM events") == [(2,)],
          "fill facts and ledger roll back together")
    cli(case, "ingress", fill, code=71, fault="postcommit")
    partial = cli(case, "recover")
    fields = ("cash", "holding", "fees", "remaining", "reserved_cash", "ledger_events")
    check(tuple(partial[k] for k in fields) == (949, 2, 1, 3, 78, 3), "partial fill ticks")
    facts_after_fill = facts(case)
    check(cli(case, "ingress", fill) == partial and facts(case) == facts_after_fill, "fill replay")
    check(query(case, "SELECT unit,SUM(amount) FROM balances GROUP BY unit ORDER BY unit")
          == [("COUPON", 0), ("PAPER", 0), ("STAMP", 0)], "ledger conservation")
    check(query(case, "SELECT linked_event FROM source_facts WHERE linked_event IS NOT NULL")
          == [("L03",)], "one fill-to-ledger link")
    snapshot = {
        "uid": 777, "accountType": "SPOT", "permissions": ["SPOT"], "canTrade": False,
        "canDeposit": False, "canWithdraw": False, "updateTime": 102,
        "balances": [{"asset": "SYNBASE", "free": "0.002", "locked": "0"},
                     {"asset": "SYNQUOTE", "free": "8.71", "locked": "0.78"}],
    }
    check(cli(case, "account_snapshot", snapshot)["snapshot"] == "MATCHED_SYNTHETIC_ONLY"
          and facts(case) == facts_after_fill, "independent literal account snapshot")
    revoked = cli(case, "revoke", lifecycle.revoke_payload(1))
    next_request = fixture.target_request(2, lifecycle.Q2, 0)
    next_request["control_revision"] = revoked["control_revision"]
    cli(case, "target", next_request, code=2)
    cli(case, "cancel_request", order)
    cli(case, "cancel_send", order, code=73, fault="post_effect")
    check(cli(case, "recover_cancel", order)["reserved_cash"] == 78, "command is not final cancel")
    cancel = fixture.execution_report(order["intent_id"], 22, "BUY", 5, "CANCELED",
                                      "CANCELED", cum=2)
    final = cli(case, "ingress", cancel)
    check(tuple(final[k] for k in fields) == (949, 2, 1, 0, 0, 3)
          and final["local_cancel_attempt_count"] == 1 and final["revoked"], "cancel settles reserve")
    check(query(case, "PRAGMA integrity_check") == [("ok",)]
          and query(case, "PRAGMA foreign_key_check") == []
          and query(case, "PRAGMA application_id") == [(0x44464359,)], "SQLite checks")

    missing_case, missing_order = prepared("missing-receipt", 2)
    cli(missing_case, "send", missing_order, code=71, fault="postcommit")
    missing = cli(missing_case, "recover_provider", missing_order)
    check(missing["provider_status"] == "HOLD_NO_LOCAL_PROVIDER_RECEIPT_NO_RESEND"
          and missing["reserved_cash"] == 52 and missing["local_send_attempt_count"] == 1,
          "missing receipt preserves reservation")
    check(cli(missing_case, "send", missing_order)["provider_status"]
          == "HOLD_ATTEMPT_ALREADY_RECORDED_NO_RESEND"
          and not list(missing_case.glob("provider-*.json")), "missing receipt never resends")

    # Characterize three crash windows as observable counterexamples.
    init_case = cwd / "case-interrupted-init"
    cli(init_case, "init", code=74, script=INTERRUPT_INIT)
    check(query(init_case, "SELECT count(*) FROM events") == [(0,)], "schema-only DB after exit")
    cli(init_case, "recover", code=2)
    cli(init_case, "init", code=2)
    partial_case, partial_order = prepared("interrupted-receipt", 2)
    cli(partial_case, "send", partial_order, code=74, script=INTERRUPT_RECEIPT)
    partial_receipt, = partial_case.glob("provider-*.json")
    check(partial_receipt.stat().st_size == 0, "empty final-name receipt after exit")
    cli(partial_case, "recover_provider", partial_order, code=2)
    torn = cli(partial_case, "recover")
    check(torn["uncertain"] and torn["reserved_cash"] == 52
          and cli(partial_case, "send", partial_order)["provider_status"]
          == "HOLD_ATTEMPT_ALREADY_RECORDED_NO_RESEND", "torn receipt stays fail closed")
    partial_zip = cwd / "interrupted.zip"
    process(["-c", GUARD + INTERRUPT_BUILD, builder, partial_zip], 74)
    check(partial_zip.stat().st_size > 0 and not is_zipfile(partial_zip), "incomplete published ZIP")
    process(["-c", GUARD + ENTRY, builder, partial_zip], 1, stderr="FileExistsError")
    check(files_before == {n: digest(install / n) for n in files_before}
          and {p.relative_to(install).as_posix() for p in install.rglob("*") if p.is_file()}
          == RUNTIME_FILES, "installation unchanged")
    check(final["external_dispatches"] == final["real_orders"] == 0
          and final["actual_qualification"] == "NOT_RUN"
          and final["real_execution_authorized"] is False, "offline-only authority")
    print(json.dumps({
        "status": "HOLD_PUBLICATION_AND_INIT",
        "python": sys.version.split()[0], "sqlite": sqlite3.sqlite_version, "os": os.name,
        "archive_sha256": ARCHIVE_HASH, "source_sha256": SOURCE_HASH,
        "repeat_build_sha256": rebuilds, "source_install_equal_files": len(files_before),
        "syntax_parse_python_3_8": True, "bundled_selfcheck": smoke,
        "independent_process_steps": steps,
        "partial_fill_ticks": {k: partial[k] for k in fields},
        "after_cancel_ticks": {k: final[k] for k in fields},
        "missing_receipt": {"status": missing["provider_status"], "reserve": 52, "attempts": 1},
        "counterexamples": {
            "interrupted_init": {"opening_events": 0, "recover_exit": 2, "retry_init_exit": 2},
            "interrupted_receipt": {"published_bytes": 0, "recover_provider_exit": 2,
                                    "preserved_reserve": 52, "attempts": 1},
            "interrupted_build": {"final_name_exists": True, "valid_zip": False,
                                  "retry_build_exit": 1},
            "preflight_replay": {"initial_proof_wrapped": True, "replay_proof_wrapped": False,
                                 "facts_unchanged_on_replay": True},
        },
        "real_orders": 0, "external_dispatches": 0, "actual_qualification": "NOT_RUN",
    }, indent=2))


if __name__ == "__main__":
    main()
