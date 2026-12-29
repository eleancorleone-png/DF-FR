from pathlib import Path
import os,json,time,hashlib
B=Path('/home/northstarlab/df-fr-usdm-arrival-synthetic-20261229-private')
os.umask(0o077)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=B/'one-shot-live-r1-001';pin=sha(p/'prelock.json')
assert pin=='687efe4e47bdf4da885827552c4ebe123eb094db4f375a738c8b81a2443e1d3a'
assert sorted(x.name for x in p.iterdir())==['prelock.json']
v={'status':'PRELOCK_REVOKED_UNEXECUTED_HOLD','reason':'CROSS_ANCHOR_EVENT_TIME_NOT_UPDATED','prelock_sha256':pin,'actual_market_requests':0,'actual_ws_connections':0,'revoked_wall_ns':time.time_ns()}
for n in ('metadata-reservation.json','ws-reservation.json','revocation-technical.json'):
 with (p/n).open('x') as f:json.dump(v,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);os.fsync(fd);os.close(fd)
src=B/'usdm-live-r1.py'
assert sha(src)=='f0d690f2b23555092e30d91db3ba0b0e3724fcecfa0d08f28c1aa885a348186b'
s=src.read_text()
a=B/'SOURCE-PLAN-R2.md'
with a.open('x') as f:f.write('# R2: all accepted frames have nondecreasing source E\nR1 remained unexecuted. The source event sequence is checked across initial and later labels and updated only after accepted frame. Same E is permitted only for exact identical nested kline; equivalent closed replay then reaches unchanged journal dedup. Across later labels or updates a changed payload at same E is refused. All prior scope and source identity, network caps and permissions remain unchanged. No live request in this revision.\n')
h=sha(a)
s=s.replace("REST='https://fapi.binance.com/fapi/v1/exchangeInfo'",f"PINS[BASE/'SOURCE-PLAN-R2.md']='{h}'\nREST='https://fapi.binance.com/fapi/v1/exchangeInfo'")
old="""  need(t>=self.first and t>=self.latest_label,'SOURCE_ORDER')
  if t==self.first:
"""
assert s.count(old)==1
s=s.replace(old,"""  need(t>=self.first and t>=self.latest_label,'SOURCE_ORDER')
  need(e>=self.last_event,'SOURCE_EVENT_ORDER')
  if t==self.first:
""")
old="""   need(e>=self.last_event,'SOURCE_EVENT_ORDER')
   if self.k['x']:
"""
assert s.count(old)==1
s=s.replace(old,"""   if self.k['x']:
""")
old="""  if not self.later:need(t==self.first+60000,'SOURCE_GAP')
  self.later=True;self.latest_label=t
  return True
"""
assert s.count(old)==1
s=s.replace(old,"""  if not self.later:need(t==self.first+60000,'SOURCE_GAP')
  if e==self.last_event:need(k==self.k,'SOURCE_SAME_EVENT_CONFLICT')
  self.later=True;self.latest_label=t;self.last_event=e;self.k=k
  return True
""")
out=B/'usdm-live-r2.py'
with out.open('x') as f:f.write(s)
print(json.dumps({'old_revocation_sha256':sha(p/'revocation-technical.json'),'r2_source_sha256':sha(out),'r2_addendum_sha256':h}))

