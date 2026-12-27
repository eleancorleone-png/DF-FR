"""Installed W0 entry point. All supported input is explicit and inline."""
import argparse
import json
from pathlib import Path
import sys
from .contract import ContractError, LIMIT_BYTES, canonical, digest, parse

def main(argv=None):
    parser = argparse.ArgumentParser(prog="df-fr")
    parser.add_argument("action", choices=("validate", "plan", "run"))
    parser.add_argument("runspec", type=Path)
    ns = parser.parse_args(argv)
    try:
        with ns.runspec.open("rb") as stream:
            spec = parse(stream.read(LIMIT_BYTES + 1))
        plan = spec.plan()
        if ns.action == "validate":
            out = {"status":"VALID_SYNTHETIC_SPEC", **plan}
        elif ns.action == "plan":
            out = {"status":"PLANNED_SYNTHETIC_ONLY", **plan}
        else:
            # This adapter deliberately performs no financial calculation. A deterministic
            # row-count/sum checksum exercises the common entry point, not market simulation.
            values = [row.value for row in spec.rows]
            result = {"fixture_count": len(values), "fixture_sum": sum(values),
                      "fixture_min": min(values), "fixture_max": max(values)}
            out = {"status":"COMPLETED_SYNTHETIC_FIXTURE", **plan,
                   "result":result,"result_sha256":digest(result)}
        sys.stdout.buffer.write(canonical(out) + b"\n")
        return 0
    except ContractError as exc:
        print(json.dumps({"status":"REFUSED", "reason":str(exc), "real_orders":0}, sort_keys=True), file=sys.stderr)
        return 2
    except OSError:
        print(json.dumps({"status":"FAILED", "reason":"CONFIG_UNREADABLE", "real_orders":0}, sort_keys=True), file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
