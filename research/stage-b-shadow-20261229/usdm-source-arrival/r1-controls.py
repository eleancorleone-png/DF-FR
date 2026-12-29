import json,importlib.util,os
from pathlib import Path
B=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('usdm_r1',B/'usdm-live-r1.py');D=importlib.util.module_from_spec(s);s.loader.exec_module(D)
os.umask(0o077);P=D.load('common_parser',D.PARSER)
T=1700000040000;N=0
def check(v):
 global N
 assert v;N+=1
def bad(f,code):
 try:f()
 except ValueError as e:check(str(e)==code)
 else:raise AssertionError('EXPECTED_REFUSAL')
def raw(n=0,closed=True,event_extra=0,opening='100',close='101'):
 t=T+n*60000
 return {'e':'kline','s':'SOLUSDT','E':t+60000+event_extra,'k':{'s':'SOLUSDT','i':'1m','x':closed,'t':t,'T':t+59999,'o':opening,'h':'103','l':'99','c':close,'v':'1','q':'101'}}
def accept(a,r):return a.accept(r)
a=D.Anchor()
check(not accept(a,raw(closed=False)))
check(not accept(a,raw(closed=False,event_extra=1,close='102')))
check(not accept(a,raw(closed=True,event_extra=2,close='102')))
check(not accept(a,raw(closed=True,event_extra=3,close='102')))
bad(lambda:accept(a,raw(closed=True,event_extra=4,close='101')),'ANCHOR_CLOSED_CONFLICT')
bad(lambda:accept(a,raw(closed=False,event_extra=5,close='102')),'ANCHOR_CLOSED_CONFLICT')
bad(lambda:accept(a,raw(-1)),'SOURCE_ORDER')
check(accept(a,raw(1)))
bad(lambda:accept(a,raw()),'SOURCE_ORDER')
check(accept(a,raw(2)))
bad(lambda:accept(a,raw(1)),'SOURCE_ORDER')
a=D.Anchor();check(not accept(a,raw(closed=False)))
bad(lambda:accept(a,raw(closed=False,event_extra=1,opening='101')),'ANCHOR_IDENTITY_CONFLICT')
bad(lambda:accept(a,raw(closed=False,event_extra=-1)),'SOURCE_EVENT_ORDER')
bad(lambda:accept(a,raw(closed=False,close='102')),'ANCHOR_SAME_EVENT_CONFLICT')
bad(lambda:accept(a,raw(2)),'SOURCE_GAP')
a=D.Anchor();check(not accept(a,raw()));check(not accept(a,raw(event_extra=1)))
check(accept(a,raw(1,False)));check(accept(a,raw(1,True)))
# Production entry never calls Anchor before source schema validation.
r=raw();r['st']=2
bad(lambda:D.validate_frame(P,json.dumps(r),int((T+60002)*1e6),200,int(T*1e6),100,1,int((T-1)*1e6)),'UM_TYPE')
out={'status':'PASS_R1_ANCHOR_ORDER_CONFLICT_SYNTHETIC_ONLY','checks':N,'market_requests':0,'ws_connections':0,'real_orders':0,'economic_values_output':0}
D.save(B/'r1-controls-technical.json',out);print(json.dumps(out))

