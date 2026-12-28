"""Reproducibility harness for synthetic controls only; file version not executed.
Pass fixed public Faber kernel, candidate and controls paths; no actual source/target/return bytes.
"""
import hashlib,sys,types
from pathlib import Path
if len(sys.argv)!=4:raise SystemExit("kernel candidate controls")
k,s,t=[Path(x).read_bytes() for x in sys.argv[1:]]
for b,h in zip((k,s,t),("8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697","681a8b1b008c7d021542eb718fa206f26ab71954032395693332b317a4fcd4a2","61a8b54f8d9ff02c9319a0d99b49c5f28e2e602d2f6a73fa7fca5e361106fea3")):
    assert hashlib.sha256(b).hexdigest()==h
pkg=types.ModuleType("df_fr_runtime")
kernel=types.ModuleType("df_fr_runtime.faber_kernel")
exec(compile(k,"pinned_faber_kernel.py","exec"),kernel.__dict__)
pkg.faber_kernel=kernel
sys.modules["df_fr_runtime"]=pkg
exec(compile(s,"ket09_outcome.py","exec"))
exec(compile(t,"synthetic_control.py","exec"))
