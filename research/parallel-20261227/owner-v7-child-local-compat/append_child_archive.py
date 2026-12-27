"""Reproduce candidate archive data append from two exact public files; no deployment."""
import hashlib,json,sys
from pathlib import Path
target,projection,receipt=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
before=target.read_bytes()
assert sha(before)=='f0c616b30f13eed2dbc74a66930fedce391a5e58e8261e1888de39cd84e5851f'
items={'b-feedback_child':(projection,'215dfc347ab33c9a94318296a901afeaf0b990e2b90a3009d3a50d4387c608db'),'b-feedback-child-receipt':(receipt,'e25314667538d6539b391b1e24f3d3803ec409662075051642eb52db776e57c9')}
s=before.decode()
for k,(p,pin) in items.items():
 raw=p.read_bytes();assert sha(raw)==pin
 s+='\nBC_ARCHIVES['+json.dumps(k)+']='+json.dumps(raw.decode(),ensure_ascii=True)+';\n'
assert sha(s.encode())=='d97e0852ee2ea0387b39bc2386667b854cf7d53a6caac912d940c5804952eb68'
target.write_text(s)
