"""Installed W0 entry point. All supported input is explicit and inline."""
import argparse
import json
from pathlib import Path
import sys
from .contract import ContractError, LIMIT_BYTES, canonical, parse
from .engine import run_fixture
from . import task_store, registry

def main(argv=None):
    parser = argparse.ArgumentParser(prog="df-fr")
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("validate", "plan", "run"):
        sub.add_parser(action).add_argument("runspec",type=Path)
    sub.add_parser("task-init").add_argument("database",type=Path)
    p = sub.add_parser("task-submit");p.add_argument("database",type=Path);p.add_argument("runspec",type=Path)
    for action in ("task-run","task-status"):
        p=sub.add_parser(action);p.add_argument("database",type=Path);p.add_argument("task_key")
    sub.add_parser('registry-init').add_argument('database',type=Path)
    p=sub.add_parser('registry-register');p.add_argument('database',type=Path);p.add_argument('asset_id');p.add_argument('asset_version',type=int);p.add_argument('task_key');p.add_argument('known_epoch',type=int);p.add_argument('effective_epoch',type=int);p.add_argument('valid_until_epoch',type=int)
    p=sub.add_parser('registry-revoke');p.add_argument('database',type=Path);p.add_argument('asset_id');p.add_argument('asset_version',type=int);p.add_argument('known_epoch',type=int);p.add_argument('effective_epoch',type=int)
    p=sub.add_parser('registry-match');p.add_argument('database',type=Path);p.add_argument('asset_id');p.add_argument('asset_version',type=int);p.add_argument('as_of',type=int);p.add_argument('requested_use',choices=('research','esa'))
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
        elif ns.action == 'registry-init':
            out=registry.init(ns.database)
        elif ns.action == 'registry-register':
            out=registry.register(ns.database,ns.asset_id,ns.asset_version,ns.task_key,ns.known_epoch,ns.effective_epoch,ns.valid_until_epoch)
        elif ns.action == 'registry-revoke':
            out=registry.revoke(ns.database,ns.asset_id,ns.asset_version,ns.known_epoch,ns.effective_epoch)
        elif ns.action == 'registry-match':
            out=registry.match(ns.database,ns.asset_id,ns.asset_version,ns.as_of,ns.requested_use)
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
    except (ContractError,task_store.TaskError,registry.RegistryError) as exc:
        print(json.dumps({"status":"REFUSED", "reason":str(exc), "real_orders":0}, sort_keys=True), file=sys.stderr)
        return 2
    except OSError:
        print(json.dumps({"status":"FAILED", "reason":"CONFIG_UNREADABLE", "real_orders":0}, sort_keys=True), file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
