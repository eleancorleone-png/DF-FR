import json,hashlib,ast
from pathlib import Path
from decimal import Decimal
R=Path(__file__).resolve().parent;new=R/'usdm-live-r1.py';old=R/'usdm-live.py'
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
P=R/'one-shot-live-r1-001';Q=R/'one-shot-live-001'
l=json.loads((P/'prelock.json').read_bytes());q=json.loads((Q/'revocation-technical.json').read_bytes())
assert h(P/'prelock.json')=='687efe4e47bdf4da885827552c4ebe123eb094db4f375a738c8b81a2443e1d3a'
assert h(new)=='f0d690f2b23555092e30d91db3ba0b0e3724fcecfa0d08f28c1aa885a348186b'
assert all(h(Path(k))==v for k,v in l['code_pins'].items())
assert set(x.name for x in P.iterdir())=={'prelock.json'}
assert q['status']=='PRELOCK_REVOKED_UNEXECUTED_HOLD' and q['actual_market_requests']==q['actual_ws_connections']==0
assert (Q/'metadata-reservation.json').is_file() and (Q/'ws-reservation.json').is_file()
t=ast.parse(new.read_text());ns={'Decimal':Decimal}
exec(compile(ast.Module(body=[x for x in t.body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in ('need','Anchor')],type_ignores=[]),'synthetic-anchor','exec'),ns)
A=ns['Anchor']
def frame(t,e,x=False,close='1'):
 return {'E':e,'k':{'s':'SOLUSDT','i':'1m','t':t,'T':t+59999,'o':'1','h':'2','l':'1','c':close,'x':x}}
a=A();assert not a.accept(frame(120000,120001));assert not a.accept(frame(120000,180001,True))
try:a.accept(frame(60000,180002,True))
except ValueError:pass
else:raise AssertionError
b=A();assert not b.accept(frame(120000,180000,True));assert b.accept(frame(180000,240000,True))
c=A();assert not c.accept(frame(120000,999999,True));accepted=c.accept(frame(180000,240000,True))
print(json.dumps(dict(status='PASS_R1_FIXED_LABEL_ORDER',prelock_pins=len(l['code_pins']),old_revoked=True,earlier_label_rejected=True,synthetic_cross_anchor_event_regression_accepted=accepted,market_requests=0)))

