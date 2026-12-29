"""Merge exactly the independent URA220 repair into frozen declared data R4."""
import argparse,difflib,hashlib,json,os,shutil
from pathlib import Path
p=argparse.ArgumentParser()
for k in ("base","ura","out"):p.add_argument("--"+k,type=Path,required=True)
a=p.parse_args();os.umask(0o077)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,h):b=p.read_bytes();assert sha(b)==h;return b
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
oldmap=json.loads(read(a.base/"source-map.json","4fa7a19e7897d58996722bece9710e4f0297fbdec4f0001e230b4e389fded278"))["new"]
assert all(sha((a.base/"candidate"/n).read_bytes())==h for n,h in oldmap.items())
a.out.mkdir(mode=0o700,exist_ok=False);dest=a.out/"candidate";shutil.copytree(a.base/"candidate",dest)
r=dest/"src/df_fr_runtime"
pins={"ura_reference.py":"bf597dcde26da900db7c0e058e63fb09ec022bd9c66c9e2821cb42a4fe0c2c0f","reviewed-topic-catalog.json":"0dbf234dfe2917464dd10b9062d185f048ab181f3eb2ec7c47b2155a24bfeca0"}
for n,v in pins.items():(r/n).write_bytes(read(a.ura/n,v))
old="0.5.14.post3+ura170.1.ebr05.faber1.ket01.sourcebound2.pair1.readside1.cultivation1.declared1"
new=old+".ura220"
for p in (dest/"pyproject.toml",r/"__init__.py"):
 s=p.read_text();assert s.count(old)==1;p.write_text(s.replace(old,new))
newmap={str(p.relative_to(dest)):sha(p.read_bytes()) for p in sorted(dest.rglob("*")) if p.is_file()}
assert set(newmap)==set(oldmap)
changes=sorted(n for n in newmap if oldmap[n]!=newmap[n])
assert set(changes)=={"pyproject.toml","src/df_fr_runtime/__init__.py","src/df_fr_runtime/ura_reference.py","src/df_fr_runtime/reviewed-topic-catalog.json"}
assert all(sha((a.base/"candidate"/n).read_bytes())==h for n,h in oldmap.items())
for n in changes:
 if n.endswith(".py"):compile((dest/n).read_bytes(),n,"exec")
patch=""
for n in changes:
 patch+="".join(difflib.unified_diff((a.base/"candidate"/n).read_text().splitlines(True),(dest/n).read_text().splitlines(True),fromfile="a/"+n,tofile="b/"+n))
(a.out/"candidate.patch").write_text(patch)
(a.out/"source-map.json").write_bytes(canon({"base":oldmap,"new":newmap,"changed":changes}))
print(json.dumps({"version":new,"files":len(newmap),"changed":changes,"patch_sha256":sha((a.out/"candidate.patch").read_bytes()),"source_map_sha256":sha((a.out/"source-map.json").read_bytes()),"unchanged":len(newmap)-len(changes)}))
