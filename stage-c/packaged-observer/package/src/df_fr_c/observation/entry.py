"""Installed read-only closed-fixture observation entry. No arbitrary executable."""
import argparse
import hashlib
import importlib
import importlib.metadata as md
import json
from pathlib import Path
import sys

PIN={
    "observe_c0.py":"037cf2108746c852ce0e3ed4330374c2f872b0a646aa64920f798d3c70d3889a",
    "legacy_observer.py":"d2b01491af41b106f9fbfba88bf35e75931495d0bbe932032f4f9c4406f282c6",
}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument("--archive-root",required=True,type=Path)
    p.add_argument("--observed-recovery-adapter",type=Path)
    for key in ("fixed-execution","fixed-unknown","bound-artificial-ledger"):
        p.add_argument("--"+key,required=True,type=Path)
    p.add_argument("--effect-db",type=Path)
    p.add_argument("--effect-sha256")
    a=p.parse_args(argv)
    if (a.effect_db is None)!=(a.effect_sha256 is None):p.error("both effect options required")
    root=Path(__file__).resolve().parent
    try:
        dist=md.distribution("df-fr-c-mock")
        installed=Path(dist.locate_file("df_fr_c/observation")).resolve()
        if (dist.version!="0.1.1" or dist.requires or sys.prefix==sys.base_prefix or
            root!=installed or not root.is_relative_to(Path(sys.prefix).resolve()) or
            not all(sha(root/name)==h for name,h in PIN.items())):
            raise ValueError("PACKAGE_IDENTITY")
        observer=importlib.import_module("df_fr_c.observation.observe_c0")
        if Path(observer.__file__).resolve()!=root/"observe_c0.py":
            raise ValueError("OBSERVER_ORIGIN")
    except (OSError,ValueError,ImportError,md.PackageNotFoundError):
        print(json.dumps({"status":"HOLD","reason":"INSTALLED_OBSERVER_IDENTITY","real_orders":0},sort_keys=True))
        return 2
    args=["--legacy-observer",str(root/"legacy_observer.py"),"--archive-root",str(a.archive_root)]
    for name in ("fixed_execution","fixed_unknown","bound_artificial_ledger"):
        args.extend(["--"+name.replace("_","-"),str(getattr(a,name))])
    if a.observed_recovery_adapter is not None:
        args.extend(["--observed-recovery-adapter",str(a.observed_recovery_adapter)])
    if a.effect_db is not None:
        args.extend(["--effect-python",sys.executable,"--effect-db",str(a.effect_db),"--effect-sha256",a.effect_sha256])
    return observer.main(args)
