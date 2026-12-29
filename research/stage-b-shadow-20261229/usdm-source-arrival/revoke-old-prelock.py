import json,hashlib,os,time
from pathlib import Path
B=Path('/home/northstarlab/df-fr-usdm-arrival-synthetic-20261229-private')
old=B/'one-shot-live-001'
os.umask(0o077)
p=old/'prelock.json'
pin=hashlib.sha256(p.read_bytes()).hexdigest()
assert pin=='c4a87f5a3e38064de78c21961c937b911eb5ab71a91c0cf770bd541460ff5fb9'
assert sorted(x.name for x in old.iterdir())==['prelock.json']
v={'status':'PRELOCK_REVOKED_UNEXECUTED_HOLD','reason':'SOURCE_ORDER_FIRST_ANCHOR_UNDERCONSTRAINED','prelock_sha256':pin,'actual_market_requests':0,'actual_ws_connections':0,'revoked_wall_ns':time.time_ns()}
for name in ('metadata-reservation.json','ws-reservation.json','revocation-technical.json'):
 with (old/name).open('x') as f:
  json.dump(v,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
fd=os.open(old,os.O_RDONLY|os.O_DIRECTORY);os.fsync(fd);os.close(fd)
print(json.dumps(v))

