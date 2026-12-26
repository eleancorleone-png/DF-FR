import ast,pathlib,hashlib
p=pathlib.Path(__file__).parent
raw=(p/"p0-parent.py").read_bytes()
assert hashlib.sha256(raw).hexdigest()=="5ce76537ebbfa4262b7ab903d0edbc3ae81a0b79807c8b43e0c8ba4a3f98247f"
s=raw.decode();tree=ast.parse(s)
wanted={"check","sha","canonical","invalid","unique","policy","utc","connection","closure"}
parts=[]
for n in tree.body:
 if isinstance(n,ast.FunctionDef) and n.name in wanted:
  parts.append(ast.get_source_segment(s,n));wanted.remove(n.name)
assert not wanted
out="import json,hashlib,re,sqlite3\nfrom datetime import datetime,timezone\n"+"\n\n".join(parts)+"\n"
(p/"p0_helpers.py").write_text(out)
print(hashlib.sha256(out.encode()).hexdigest())
