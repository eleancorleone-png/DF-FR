"""Installed W0 entry point. All supported input is explicit and inline."""
import argparse
import json
from pathlib import Path
import sys
from .contract import ContractError, LIMIT_BYTES, canonical, parse
from .engine import run_fixture
from . import task_store

def main(argv=None):
    parser = argparse.ArgumentParser(prog="df-fr")
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("validate", "plan", "run"):
        sub.add_parser(action).add_argument("runspec",type=Path)
    sub.add_parser("task-init").add_argument("database",type=Path)
    p = sub.add_parser("task-submit");p.add_argument("database",type=Path);p.add_argument("runspec",type=Path)
    for action in ("task-run","task-status"):
        p=sub.add_parser(action);p.add_argument("database",type=Path);p.add_argument("task_key")
    ns = parser.parse_args(argv)
    try:
        if ns.action == "task-init":
            out=task_store.init(ns.database)
        elif ns.action == "task-submit":
            with ns.runspec.open("rb") as stream:
                out=task_store.submit(ns.database,stream.read(LIMIT_BYTES + 1))
        elif ns.action == "task-run":
            out=task_store.execute(ns.database,ns.task_key)
        elif ns.action == "task-status":
            out=task_store.inspect(ns.database,ns.task_key)
        else:
            with ns.runspec.open("rb") as stream:
                spec = parse(stream.read(LIMIT_BYTES + 1))
            plan = spec.plan()
            if ns.action == "validate":
                out = {"status":"VALID_SYNTHETIC_SPEC", **plan}
            elif ns.action == "plan":
                out = {"status":"PLANNED_SYNTHETIC_ONLY", **plan}
            else:
                out = run_fixture(spec)
        sys.stdout.buffer.write(canonical(out) + b"\n")
        return 0
    except (ContractError,task_store.TaskError) as exc:
        print(json.dumps({"status":"REFUSED", "reason":str(exc), "real_orders":0}, sort_keys=True), file=sys.stderr)
        return 2
    except OSError:
        print(json.dumps({"status":"FAILED", "reason":"CONFIG_UNREADABLE", "real_orders":0}, sort_keys=True), file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
