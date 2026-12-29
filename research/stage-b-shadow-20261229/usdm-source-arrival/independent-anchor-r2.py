import json,ast,hashlib
from pathlib import Path
from decimal import Decimal
R=Path(__file__).resolve().parent;S=R/'usdm-live-r2.py';D=R/'one-shot-live-r2-001';O=R/'one-shot-live-r1-001'
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
l=json.loads((D/'prelock.json').read_bytes());assert h(D/'prelock.json')=='9dc11acfeec46d214bcd128bb2a35a7bff6aee356f6a674dc078763039504710' and all(h(Path(k))==v for k,v in l['code_pins'].items())
assert [x.name for x in D.iterdir()]==['prelock.json']
r=json.loads((O/'revocation-technical.json').read_bytes());assert r['actual_market_requests']==r['actual_ws_connections']==0 and (O/'metadata-reservation.json').is_file() and (O/'ws-reservation.json').is_file()
tree=ast.parse(S.read_text());ns={'Decimal':Decimal}
exec(compile(ast.Module(body=[x for x in tree.body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in ('need','Anchor')],type_ignores=[]),'synthetic-anchor-only','exec'),ns)
def frame(t,e,x=True,close='1'):return {'E':e,'k':{'s':'SOLUSDT','i':'1m','t':t,'T':t+59999,'o':'1','h':'2','l':'1','c':close,'x':x}}
A=ns['Anchor'];a=A();assert not a.accept(frame(120000,999999,True))
try:a.accept(frame(180000,240000,True))
except ValueError as ex:assert str(ex)=='SOURCE_EVENT_ORDER'
else:raise AssertionError
b=A();assert not b.accept(frame(120000,180000));assert b.accept(frame(180000,240000));assert b.accept(frame(180000,240000))
for f,c in [(frame(180000,240000,True,'2'),'SOURCE_SAME_EVENT_CONFLICT'),(frame(240000,230000),'SOURCE_EVENT_ORDER')]:
 try:b.accept(f)
 except ValueError as ex:assert str(ex)==c
 else:raise AssertionError
print(json.dumps(dict(status='PASS_R2_MINIMAL_EVENT_ORDER_REPAIR',pins=len(l['code_pins']),prior_counterexample_rejected=True,identical_same_event_preserved=True,same_event_conflict_rejected=True,later_event_regression_rejected=True,old_revoked=True,market_requests=0)))

