"""Compare R0 and R1 using only pinned offline packages and disposable local cases."""
import argparse
import base64
import hashlib
from importlib import import_module
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sqlite3
import stat
import subprocess
import sys
from tempfile import mkdtemp
from time import monotonic, sleep
from zipfile import ZipFile, is_zipfile


R0_HASH = "733f5d1667cdef3b35638d9bd72b07c6e6177aab0ab499f3822b5a499bbc32e2"
AUTHOR_HASHES = {
    "df-fr-app59-offline-r1.zip": "0ae46b4deb949dfad7ce9a89e0951a2d9c6e7ff021dc1caf323e4a7e104a24bf",
    "app59-r1-source.zip": "fe1c7c06cc2223ef39867770b23eeb08485383cee2c357713c23e61df452f615",
    "app59-r1-integration.patch": "23dd39a24b85d32e48623fe7c41f4d182cca2df86ef0bcef1276abe1d491986a",
    "app59-r1-fault-test.py": "54376b5ce0cf1fcdcae256a40ab52efe7142ec3c43520d689dae635ac02bafbb",
    "app59-r1-review.md": "be76bedb580f590eb01c5d65abea62a1da48145d9a5dff7d54e66c5b0ffc8383",
    "app59-r1-technical.json": "d24a4f961d416f9d1943949185f110d6647d6a6e97d47c7e24fea467264ff64a",
}
MODULES = {
    "__main__.py", "catalog_source.py", "fixtures.py", "instrument_preflight.py",
    "lifecycle.py", "local_storage.py", "provider_port.py", "receipts.py", "smoke.py",
    "spot_offline.py", "df_fr_c/__init__.py", "df_fr_c/ledger_mock.py",
    "df_fr_c/ledger_oracle.py", "df_fr_c/mock_contract.py",
}
GUARD = """
import os, runpy, sys
from pathlib import Path
work = Path.cwd()
roots = (work.parent, Path(sys.base_prefix).resolve())
def guard(event, args):
    if event.startswith("socket.") or event in ("subprocess.Popen", "os.system"):
        raise RuntimeError("unexpected external I/O: " + event)
    if event == "open" and isinstance(args[0], (str, bytes)):
        path = Path(os.fsdecode(args[0])).resolve()
        if not any(path.is_relative_to(root) for root in roots):
            raise RuntimeError("unexpected file access: " + str(path))
    if event == "sqlite3.connect":
        name = os.fspath(args[0])
        inside = (name.startswith(work.as_uri() + "/") if name.startswith("file:")
                  else Path(name).resolve().is_relative_to(work))
        if not inside:
            raise RuntimeError("unexpected SQLite path: " + name)
sys.addaudithook(guard)
sys.argv = sys.argv[1:]
"""
ENTRY = 'runpy.run_path(sys.argv[0], run_name="__main__")'
SCHEMA_EXIT = """
sys.path.insert(0, sys.argv[0])
import lifecycle
original = lifecycle.L._init_storage
def schema_exit(path, app):
    original(path, app)
    os._exit(74)
lifecycle.L._init_storage = schema_exit
lifecycle.main()
"""
ZIP_EXIT = """
from zipfile import ZipFile
original = ZipFile.writestr
def stop(self, *args, **kwargs):
    original(self, *args, **kwargs)
    self.fp.flush()
    os._exit(74)
ZipFile.writestr = stop
""" + ENTRY
R0_RECEIPT_EXIT = """
sys.path.insert(0, sys.argv[0])
import lifecycle
def stop(fd, mode, *args, **kwargs):
    if mode == "w":
        os._exit(74)
    raise RuntimeError("unexpected fdopen mode")
lifecycle.os.fdopen = stop
lifecycle.main()
"""
R1_RECEIPT_EXIT = """
sys.path.insert(0, sys.argv[0])
import lifecycle
original = Path.write_bytes
def stop(path, content):
    if path.name.startswith(".app59-") and path.suffix == ".tmp":
        original(path, content[:13])
        os._exit(74)
    return original(path, content)
Path.write_bytes = stop
lifecycle.main()
"""
LINK_EXIT = """
original = os.link
def stop(src, dst, *args, **kwargs):
    if os.environ["APP59_LINK_EXIT"] == "after":
        original(src, dst, *args, **kwargs)
    os._exit(74)
os.link = stop
""" + ENTRY
LINK_RACE = """
from time import monotonic, sleep
def barrier(event, args):
    if event == "os.link":
        Path(os.environ["APP59_READY"]).touch()
        limit = monotonic() + 15
        while not Path(os.environ["APP59_RELEASE"]).exists():
            if monotonic() >= limit:
                raise RuntimeError("publication test barrier timed out")
            sleep(.02)
sys.addaudithook(barrier)
""" + ENTRY


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract(path, expected_hash, expected_members, destination):
    require(digest(path) == expected_hash, f"archive hash {path.name}")
    with ZipFile(path) as archive:
        names = archive.namelist()
        require(len({name.casefold() for name in names}) == len(names)
                and set(names) == expected_members, f"archive names {path.name}")
        for entry in archive.infolist():
            name = PurePosixPath(entry.filename)
            require(name.as_posix() == entry.filename and not name.is_absolute()
                    and all(p not in (".", "..") and ":" not in p and "\\" not in p
                            for p in name.parts)
                    and stat.S_ISREG(entry.external_attr >> 16) and not entry.flag_bits & 1,
                    f"archive member {entry.filename}")
        require(archive.testzip() is None, f"archive CRC {path.name}")
        destination.mkdir()
        archive.extractall(destination)
    return {name: digest(destination / name) for name in names}


def query(case, sql):
    with sqlite3.connect((case / "mock.sqlite").as_uri() + "?mode=ro", uri=True) as db:
        return db.execute(sql).fetchall()


def facts(case):
    return query(case, "SELECT * FROM source_facts ORDER BY seq")


def validate_output(result, code, stderr=""):
    require(result.returncode == code and stderr in result.stderr
            and (stderr or not result.stderr), (result.returncode, result.stdout, result.stderr))
    return result.stdout


def wait_for(paths, children):
    deadline = monotonic() + 10
    while not all(path.exists() for path in paths):
        require(all(process.poll() is None for process in children), "worker left before barrier")
        require(monotonic() < deadline, "workers did not reach publication barrier")
        sleep(.02)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("r1_artifacts", type=Path)
    parser.add_argument("r0_zip", type=Path)
    parser.add_argument("r0_builder", type=Path)
    parser.add_argument("github_blobs", type=Path, help="independently verified fixed baseline JSON")
    parser.add_argument("run_parent", type=Path)
    args = parser.parse_args()
    author = args.r1_artifacts.resolve()
    root = Path(mkdtemp(prefix="app59-r1-cold-", dir=args.run_parent.resolve()))
    cwd = root / "cases"
    cwd.mkdir()
    version = {id_: root / id_ for id_ in ("r0", "r1")}
    retained = {name: digest(author / name) for name in AUTHOR_HASHES}
    require(retained == AUTHOR_HASHES, "R1 author input hashes")
    r1_zip = author / "df-fr-app59-offline-r1.zip"
    installed = {"r0": extract(args.r0_zip.resolve(), R0_HASH, MODULES, version["r0"]),
                 "r1": extract(r1_zip, AUTHOR_HASHES[r1_zip.name], MODULES, version["r1"])}
    source_names = MODULES | {"build_portable.py", "controls.py"}
    source = root / "review-source"
    extract(author / "app59-r1-source.zip", AUTHOR_HASHES["app59-r1-source.zip"],
            {"app59-r1-source/" + name for name in source_names}, source)
    source /= "app59-r1-source"
    require(all(digest(source / n) == h for n, h in installed["r1"].items()),
            "source and installation must agree")
    require({n for n in MODULES if installed["r0"][n] != installed["r1"][n]}
            == {"local_storage.py", "lifecycle.py"}, "R0 to R1 runtime change scope")
    r0_source = root / "r0-builder"
    r0_source.mkdir()
    shutil.copyfile(args.r0_builder.resolve(), r0_source / "build_portable.py")
    for name in MODULES:
        target = r0_source / name
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(version["r0"] / name, target)
    old_builder = r0_source / "build_portable.py"
    builder = source / "build_portable.py"
    environment = {k: os.environ[k] for k in ("SystemRoot", "WINDIR") if k in os.environ}
    environment.update(TEMP=str(cwd), TMP=str(cwd), TMPDIR=str(cwd))
    binary = [sys.executable, "-I", "-B", "-S"]
    records = []

    def process(arguments, code=0, stderr="", *, variables=None):
        result = subprocess.run([*binary, *map(str, arguments)], cwd=cwd,
                                env={**environment, **(variables or {})}, capture_output=True,
                                text=True, timeout=25)
        return validate_output(result, code, stderr)

    def arguments_for(id_, case, action, payload=None, *, fault="none", hook=ENTRY):
        command = ["-c", GUARD + hook, version[id_], case, action, "--fault", fault]
        if payload is not None:
            command += ["--json", json.dumps(payload)]
        return command

    def cli(id_, case, action, payload=None, *, code=0, fault="none", hook=ENTRY, variables=None):
        output = process(arguments_for(id_, case, action, payload, fault=fault, hook=hook),
                         code, variables=variables)
        value = json.loads(output) if output else None
        if code == 2:
            require(value == {"status": "HOLD", "real_orders": 0}, (id_, case.name, action, value))
        records.append({"version": id_, "case": case.name, "action": action,
                        "fault": fault, "exit": code})
        return value

    def worker(arguments, ready, release):
        return subprocess.Popen([*binary, *map(str, arguments)], cwd=cwd, text=True,
                                env={**environment, "APP59_READY": str(ready),
                                     "APP59_RELEASE": str(release)},
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def finish(child):
        stdout, stderr = child.communicate(timeout=15)
        return subprocess.CompletedProcess(child.args, child.returncode, stdout, stderr)

    def build(program, target, *, hook=ENTRY, code=0, stderr="", variables=None):
        process(["-c", GUARD + hook, program, target], code, stderr, variables=variables)

    def opening(state):
        require((state["cash"], state["holding"], state["ledger_events"], state["control_revision"])
                == (1000, 0, 2, 0), "complete opening state")

    smoke = json.loads(process([version["r1"], "selfcheck"]))
    require(smoke["status"] == "PASS_INSTALLED_APP59_OFFLINE_ONLY", "R1 extracted CLI selfcheck")
    require("usage:" in process([version["r1"], "--help"]), "R1 portable entry point")
    rebuilt = [cwd / name for name in ("r1-rebuilt-a.zip", "r1-rebuilt-b.zip")]
    for archive in rebuilt:
        build(builder, archive)
    require(all(archive.read_bytes() == r1_zip.read_bytes() for archive in rebuilt),
            "two source builds are byte identical")
    r0_test_build = cwd / "r0-reference.zip"
    build(old_builder, r0_test_build)
    require(digest(r0_test_build) == R0_HASH, "historical R0 builder provenance")

    # Re-use the independently acquired fixed GitHub blobs from the R0 review.
    baseline = json.loads(args.github_blobs.read_text(encoding="utf-8-sig"))
    checkout = root / "fixed-baseline"
    candidate = checkout / "stage-c/engineering/instrument-preflight-20261231/candidate"
    candidate.mkdir(parents=True)
    for name, record in baseline.items():
        data = base64.b64decode(record["base64"], validate=True)
        blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        require(blob == record["sha"], f"fixed Git blob {name}")
        path = candidate / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(data)
    git_patch = author / "app59-r1-integration.patch"
    for options in (["--check"], []):
        subprocess.run(["git", "-c", "core.autocrlf=false", "apply", *options, str(git_patch)],
                       cwd=checkout, check=True,
                       env={**os.environ, "GIT_CEILING_DIRECTORIES": str(root)}, timeout=25)
    require({p.relative_to(candidate).as_posix() for p in candidate.rglob("*.py")} == source_names,
            "patched candidate module list")
    require(all((candidate / name).read_bytes() == (source / name).read_bytes()
                for name in source_names), "patched fixed baseline matches supplied source")
    patched_zip = cwd / "r1-patched.zip"
    build(candidate / "build_portable.py", patched_zip)
    require(patched_zip.read_bytes() == r1_zip.read_bytes(), "patched fixed-baseline build")

    sys.path.insert(0, str(version["r1"]))
    fixture = import_module("fixtures")
    lifecycle = import_module("lifecycle")

    def preflight_case(id_, label):
        case = cwd / ("case-" + label)
        opening(cli(id_, case, "init"))
        cli(id_, case, "activate", lifecycle.ACTIVATION)
        request = fixture.target_request(1, lifecycle.Q, 3)
        state = cli(id_, case, "target", request)
        order = {"intent_id": state["intent_id"]}
        return case, order, fixture.preflight_request(state, order)

    def prepared(id_, label):
        case, order, request = preflight_case(id_, label)
        cli(id_, case, "instrument_preflight", request)
        require(cli(id_, case, "prepare", order)["dispatch_allowed"] is False,
                "prepared descriptor must be inert")
        return case, order

    r0_bad_zip = cwd / "r0-interrupted.zip"
    build(old_builder, r0_bad_zip, hook=ZIP_EXIT, code=74)
    require(r0_bad_zip.stat().st_size > 0 and not is_zipfile(r0_bad_zip), "R0 ZIP counterexample")
    build(old_builder, r0_bad_zip, code=1, stderr="FileExistsError")
    r0_bad_case = cwd / "case-r0-schema"
    cli("r0", r0_bad_case, "init", code=74, hook=SCHEMA_EXIT)
    require(query(r0_bad_case, "SELECT count(*) FROM events") == [(0,)], "R0 schema-only case")
    cli("r0", r0_bad_case, "recover", code=2)
    cli("r0", r0_bad_case, "init", code=2)
    legacy_db = digest(r0_bad_case / "mock.sqlite")
    cli("r1", r0_bad_case, "init", code=2)
    cli("r1", r0_bad_case, "recover", code=2)
    require(digest(r0_bad_case / "mock.sqlite") == legacy_db, "preserve incomplete legacy DB")
    r0_sent, r0_order = prepared("r0", "r0-empty-receipt")
    cli("r0", r0_sent, "send", r0_order, code=74, hook=R0_RECEIPT_EXIT)
    r0_receipt, = r0_sent.glob("provider-*.json")
    require(r0_receipt.stat().st_size == 0, "R0 empty published receipt")
    cli("r0", r0_sent, "recover_provider", r0_order, code=2)
    r0_pre, order, request = preflight_case("r0", "r0-preflight")
    first = cli("r0", r0_pre, "instrument_preflight", request)
    old_rows = facts(r0_pre)
    replay = cli("r0", r0_pre, "instrument_preflight", request)
    require(replay == first["preflight_proof"] and "preflight_proof" not in replay
            and facts(r0_pre) == old_rows, "R0 changed response on preflight replay")

    r1_retry = cwd / "r1-interrupted.zip"
    build(builder, r1_retry, hook=ZIP_EXIT, code=74)
    require(not r1_retry.exists(), "R1 must hide incomplete ZIP")
    build(builder, r1_retry)
    require(digest(r1_retry) == AUTHOR_HASHES[r1_zip.name], "R1 same-name ZIP recovery")
    evidence = cwd / "existing-evidence.zip"
    evidence.write_bytes(b"existing synthetic evidence\n")
    build(builder, evidence, code=1, stderr="FileExistsError")
    require(evidence.read_bytes() == b"existing synthetic evidence\n", "preserve existing build target")
    build(builder, r1_retry, code=1, stderr="FileExistsError")
    require(digest(r1_retry) == AUTHOR_HASHES[r1_zip.name], "preserve complete existing archive")
    after_zip = cwd / "r1-after-link.zip"
    build(builder, after_zip, hook=LINK_EXIT, code=74, variables={"APP59_LINK_EXIT": "after"})
    require(after_zip.read_bytes() == r1_zip.read_bytes(), "ZIP visible only in complete form")
    build(builder, after_zip, code=1, stderr="FileExistsError")

    race_target = cwd / "r1-build-race.zip"
    release = cwd / "release-build"
    checked = [cwd / f"ready-build-{i}" for i in range(2)]
    workers = [worker(["-c", GUARD + LINK_RACE, builder, race_target], mark, release)
               for mark in checked]
    try:
        wait_for(checked, workers)
        require(not race_target.exists(), "no build visible before either atomic publication")
        release.touch()
        build_race = sorted([finish(child) for child in workers], key=lambda p: p.returncode)
    finally:
        release.touch()
        for child in workers:
            if child.poll() is None:
                child.kill()
                child.communicate()
    validate_output(build_race[0], 0)
    validate_output(build_race[1], 1, "FileExistsError")
    require(race_target.read_bytes() == r1_zip.read_bytes(), "unique complete concurrent publication")

    for label, hook, variables in (
        ("schema", SCHEMA_EXIT, None), ("before-link", LINK_EXIT, {"APP59_LINK_EXIT": "before"})
    ):
        case = cwd / ("case-r1-init-" + label)
        cli("r1", case, "init", code=74, hook=hook, variables=variables)
        require(not (case / "mock.sqlite").exists(), f"R1 partial database visible at {label}")
        cli("r1", case, "recover", code=2)
        opening(cli("r1", case, "init"))
        opening(cli("r1", case, "recover"))
    after_case = cwd / "case-r1-init-after-link"
    cli("r1", after_case, "init", code=74, hook=LINK_EXIT, variables={"APP59_LINK_EXIT": "after"})
    opening(cli("r1", after_case, "recover"))
    after_hash = digest(after_case / "mock.sqlite")
    cli("r1", after_case, "init", code=2)
    require(digest(after_case / "mock.sqlite") == after_hash, "preserve fully published case")

    journal_case = cwd / "case-r1-journal-evidence"
    journal_case.mkdir()
    journal = journal_case / "mock.sqlite-journal"
    journal.write_bytes(b"synthetic sidecar evidence")
    cli("r1", journal_case, "init", code=2)
    require(journal.read_bytes() == b"synthetic sidecar evidence"
            and not (journal_case / "mock.sqlite").exists(), "preserve orphan sidecar")
    race_case = cwd / "case-r1-init-race"
    release = cwd / "release-init"
    ready = cwd / "ready-init"
    first_init = worker(arguments_for("r1", race_case, "init", hook=LINK_RACE), ready, release)
    try:
        wait_for([ready], [first_init])
        require(not (race_case / "mock.sqlite").exists(), "no DB before initialization publication")
        cli("r1", race_case, "init", code=2)
        release.touch()
        init_output = validate_output(finish(first_init), 0)
    finally:
        release.touch()
        if first_init.poll() is None:
            first_init.kill()
            first_init.communicate()
    opening(json.loads(init_output))
    opening(cli("r1", race_case, "recover"))
    require(query(race_case, "SELECT event_id FROM events ORDER BY seq") == [("L01",), ("L02",)]
            and query(race_case, "PRAGMA integrity_check") == [("ok",)], "exact single initialization")

    case, order, request = preflight_case("r1", "r1-preflight")
    before = facts(case)
    cli("r1", case, "instrument_preflight", request, code=72, fault="precommit")
    require(facts(case) == before, "preflight rollback")
    cli("r1", case, "instrument_preflight", request, code=71, fault="postcommit")
    accepted = facts(case)
    expected_proof = json.loads(accepted[-1][2])["data"]["proof"]
    state = cli("r1", case, "recover")
    answer = cli("r1", case, "instrument_preflight", request)
    require(answer == {**state, "preflight_proof": expected_proof}
            and answer == cli("r1", case, "instrument_preflight", request)
            and len(accepted) == len(before) + 1 and facts(case) == accepted,
            "R1 stable preflight response after committed response loss")
    amended = json.loads(json.dumps(request))
    amended["exchange_info"]["serverTime"] += 1
    amended["source_hashes"]["exchange_info"] = lifecycle.sha(amended["exchange_info"])
    cli("r1", case, "instrument_preflight", amended, code=2)
    require(facts(case) == accepted, "conflicting but well-formed preflight cannot replace proof")
    normal_case, normal_order, normal_request = preflight_case("r1", "r1-preflight-normal")
    first = cli("r1", normal_case, "instrument_preflight", normal_request)
    require(first == cli("r1", normal_case, "instrument_preflight", normal_request),
            "R1 first response equals replay")
    cli("r1", normal_case, "prepare", normal_order)
    cli("r1", normal_case, "instrument_preflight", normal_request, code=2)
    kept_case = cwd / "case-r1-provider-evidence"
    shutil.copytree(normal_case, kept_case)
    normal_id = normal_order["intent_id"]
    provider_name = "provider-" + normal_id + ".json"
    kept = kept_case / provider_name
    kept.write_bytes(b"prior synthetic evidence")
    before_kept = facts(kept_case)
    cli("r1", kept_case, "send", normal_order, code=2)
    require(facts(kept_case) == before_kept and kept.read_bytes() == b"prior synthetic evidence",
            "fresh submission must preserve existing receipt evidence")
    cli("r1", normal_case, "send", normal_order, code=74, hook=LINK_EXIT,
        variables={"APP59_LINK_EXIT": "after"})
    published = (normal_case / provider_name).read_bytes()
    require(published.endswith(b"\n") and not published.endswith(b"\r\n")
            and json.loads(published)["real_orders"] == 0, "complete R1 receipt after link")
    require(cli("r1", normal_case, "recover_provider", normal_order)["order_status"] == "NEW",
            "recover committed R1 send after response loss")
    cli("r1", normal_case, "cancel_request", normal_order)
    cli("r1", normal_case, "cancel_send", normal_order, code=73, fault="post_effect")
    require(cli("r1", normal_case, "recover_cancel", normal_order)["reserved_cash"] == 78,
            "R1 cancel command does not settle reserve")
    normal_cancel = fixture.execution_report(normal_id, 91, "BUY", 3, "CANCELED", "CANCELED")
    normal_final = cli("r1", normal_case, "ingress", normal_cancel)
    require((normal_final["reserved_cash"], normal_final["ledger_events"],
             normal_final["local_send_attempt_count"], normal_final["local_cancel_attempt_count"])
            == (0, 2, 1, 1), "independent R1 send, recovery and definitive cancel")

    sending, order = prepared("r1", "r1-receipt-crash")
    cli("r1", sending, "send", order, code=74, hook=R1_RECEIPT_EXIT)
    name = "provider-" + order["intent_id"] + ".json"
    require(not (sending / name).exists()
            and any(p.stat().st_size == 13 for p in sending.glob(".app59-*.tmp")),
            "truncated staging receipt must stay unpublished")
    for label, payload in (("missing", None), ("empty", b""), ("truncated", b'{"scope":')):
        case = cwd / ("case-r1-provider-" + label)
        shutil.copytree(sending, case)
        if payload is not None:
            (case / name).write_bytes(payload)
        before = facts(case)
        response = cli("r1", case, "recover_provider", order, code=0 if payload is None else 2)
        if payload is None:
            require(response["provider_status"] == "HOLD_NO_LOCAL_PROVIDER_RECEIPT_NO_RESEND",
                    "missing receipt must hold")
        state = cli("r1", case, "recover")
        replay = cli("r1", case, "send", order)
        require(replay["provider_status"] == "HOLD_ATTEMPT_ALREADY_RECORDED_NO_RESEND"
                and state["reserved_cash"] == 78 and state["local_send_attempt_count"] == 1
                and state["uncertain"] and facts(case) == before, f"unknown send stays closed: {label}")
        require((not (case / name).exists() if payload is None else (case / name).read_bytes() == payload),
                f"preserve existing receipt evidence: {label}")

    legacy, legacy_order = prepared("r0", "legacy-complete")
    cli("r0", legacy, "send", legacy_order, code=73, fault="post_effect")
    legacy_receipt, = legacy.glob("provider-*.json")
    legacy_send_bytes = legacy_receipt.read_bytes()
    require(legacy_send_bytes.endswith(b"\r\n" if os.name == "nt" else b"\n"),
            "R0 output generated by the installed package")
    recovered = cli("r1", legacy, "recover_provider", legacy_order)
    require(recovered["order_status"] == "NEW" and recovered["local_send_attempt_count"] == 1,
            "R1 recovers real R0 synthetic receipt")
    iid = legacy_order["intent_id"]
    fill = fixture.execution_report(iid, 51, "BUY", 3, "TRADE", "PARTIALLY_FILLED",
                                    last=1, cum=1, fee=1, trade=71)
    partial = cli("r1", legacy, "ingress", fill)
    require((partial["cash"], partial["holding"], partial["fees"], partial["reserved_cash"],
             partial["ledger_events"]) == (974, 1, 1, 52, 3), "mixed-version partial fill")
    require(cli("r0", legacy, "recover") == partial, "R0 reads R1-updated case")
    cli("r1", legacy, "cancel_request", legacy_order)
    cancel = fixture.execution_report(iid, 52, "BUY", 3, "CANCELED", "CANCELED", cum=1)
    cancel_crash = cwd / "case-r1-cancel-crash"
    shutil.copytree(legacy, cancel_crash)
    cli("r1", cancel_crash, "cancel_send", legacy_order, code=74, hook=R1_RECEIPT_EXIT)
    cancel_name = "cancel-provider-" + iid + ".json"
    require(not (cancel_crash / cancel_name).exists(), "cancel receipt remains staged")
    before_cancel = facts(cancel_crash)
    for label, payload in (("missing", None), ("empty", b""), ("truncated", b'{"scope":')):
        case = cwd / ("case-r1-cancel-" + label)
        shutil.copytree(cancel_crash, case)
        if payload is not None:
            (case / cancel_name).write_bytes(payload)
        state = cli("r1", case, "recover_cancel", legacy_order, code=0 if payload is None else 2)
        if payload is None:
            require(state["cancel_provider_status"] == "HOLD_NO_LOCAL_CANCEL_RECEIPT_NO_RESEND",
                    "missing cancel receipt must hold")
        cli("r1", case, "ingress", cancel, code=2)
        replay = cli("r1", case, "cancel_send", legacy_order)
        require(replay["cancel_provider_status"] == "HOLD_CANCEL_ATTEMPT_ALREADY_RECORDED_NO_RESEND"
                and replay["reserved_cash"] == 52 and replay["local_cancel_attempt_count"] == 1
                and facts(case) == before_cancel, f"unknown cancel stays closed: {label}")
        require((not (case / cancel_name).exists() if payload is None
                 else (case / cancel_name).read_bytes() == payload), f"preserve cancel evidence: {label}")
    cli("r0", legacy, "cancel_send", legacy_order, code=73, fault="post_effect")
    legacy_cancel, = legacy.glob("cancel-provider-*.json")
    legacy_cancel_bytes = legacy_cancel.read_bytes()
    require(legacy_cancel_bytes.endswith(b"\r\n" if os.name == "nt" else b"\n"), "R0 cancel bytes")
    step = cli("r1", legacy, "recover_cancel", legacy_order)
    require(step["reserved_cash"] == 52, "cancel command receipt must not release reserve")
    final = cli("r1", legacy, "ingress", cancel)
    require((final["cash"], final["holding"], final["fees"], final["reserved_cash"],
             final["ledger_events"], final["local_cancel_attempt_count"]) == (974, 1, 1, 0, 3, 1)
            and cli("r0", legacy, "recover") == final, "legacy interoperability and final reserve")
    require(query(legacy, "PRAGMA integrity_check") == [("ok",)]
            and query(legacy, "PRAGMA foreign_key_check") == []
            and query(legacy, "PRAGMA application_id") == [(0x44464359,)]
            and query(legacy, "SELECT unit,SUM(amount) FROM balances GROUP BY unit ORDER BY unit")
            == [("COUPON", 0), ("PAPER", 0), ("STAMP", 0)], "exact ledger and identity")
    require(legacy_receipt.read_bytes() == legacy_send_bytes
            and legacy_cancel.read_bytes() == legacy_cancel_bytes, "R0 receipts preserved")
    for id_, directory in version.items():
        require({p.relative_to(directory).as_posix(): digest(p)
                 for p in directory.rglob("*") if p.is_file()} == installed[id_],
                f"{id_} installation unchanged")
    require({name: digest(author / name) for name in retained} == retained, "R1 author artifacts unchanged")
    require(not final["real_execution_authorized"] and final["actual_qualification"] == "NOT_RUN"
            and final["external_dispatches"] == final["real_orders"] == 0, "offline authority")
    print(json.dumps({
        "schema": "df-fr-app59-r1-independent-review/v1", "decision": "GO_WINDOWS_SYNTHETIC_OFFLINE_ONLY",
        "historical_r0_decision": "HOLD_PRESERVED", "run_directory": root.name,
        "runtime": {"python": sys.version.split()[0], "sqlite": sqlite3.sqlite_version, "os": os.name},
        "independent_test_sha256": digest(Path(__file__).resolve()),
        "input_sha256": retained, "historical_r0_zip_sha256": R0_HASH,
        "baseline": {"repository": "eleancorleone-png/DF-FR",
                     "commit": "c6d8b7a8b9f9f08479ebf30f170d9be864eaab54",
                     "verified_cached_blob_ids": {n: r["sha"] for n, r in baseline.items()},
                     "cumulative_patch_check_and_apply": True, "matching_source_files": len(source_names)},
        "build_sha256": {p.name: digest(p) for p in [*rebuilt, patched_zip, r1_retry, after_zip, race_target]},
        "build_concurrent_exits": [p.returncode for p in build_race],
        "init_concurrent_exits": [0, 2],
        "r0_counterexamples_reproduced": ["zip", "opening_database", "empty_receipt", "preflight_shape"],
        "r1_preflight_rollback_commit_and_replay": True,
        "r1_preflight_conflict_and_after_prepare_refused": True,
        "r1_existing_provider_receipt_preserved": True,
        "r1_published_send_recovery_and_definitive_cancel": True,
        "r1_missing_empty_truncated_send_and_cancel_preserved": True,
        "r0_r1_compatible_case_and_legacy_crlf_receipts": True,
        "legacy_partial_fill": {k: partial[k] for k in ("cash", "holding", "fees", "reserved_cash")},
        "legacy_after_cancel": {k: final[k] for k in ("cash", "holding", "fees", "reserved_cash", "ledger_events")},
        "bundled_selfcheck": smoke, "independent_cli_steps": records,
        "process_faults_tested": True, "power_loss_tested": False, "posix_runtime_tested": False,
        "trusted_hardlink_capable_local_filesystem_required": True,
        "real_execution_authorized": False, "actual_qualification": "NOT_RUN",
        "real_orders": 0, "external_dispatches": 0,
    }, indent=2))


if __name__ == "__main__":
    main()
