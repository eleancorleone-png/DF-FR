"""Reproduce only the post1 public projection append, not private Site source."""
import hashlib,json,sys
from pathlib import Path
target,projection=map(Path,sys.argv[1:])
sha=lambda b:hashlib.sha256(b).hexdigest()
before=target.read_bytes();raw=projection.read_bytes()
assert sha(before)=='d97e0852ee2ea0387b39bc2386667b854cf7d53a6caac912d940c5804952eb68'
assert sha(raw)=='db452c30ebbeff00593f32386376ea02a5cb0aa3083a96e6e22790b98aaef138'
out=before.decode()+'\nBC_ARCHIVES["b-capture_post1"]='+json.dumps(raw.decode(),ensure_ascii=True)+';\n'
assert sha(out.encode())=='7f26d17437897afd776e13c3b82ec843b5a1b0510ce6862cd05f76c76d6d473d'
target.write_text(out)
