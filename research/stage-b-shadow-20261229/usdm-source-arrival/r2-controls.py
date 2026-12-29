import json,importlib.util,os
from pathlib import Path
B=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('usdm_r2',B/'usdm-live-r2.py');D=importlib.util.module_from_spec(s);s.loader.exec_module(D)
os.umask(0o077);P=D.load('r2_parser',D.PARSER);T=1700000040000;N=0
def check(v):
 global N
 assert v;N+=1
def raw(n,extra=0,close='101',closed=True):
 t=T+n*60000
 return {'e':'kline','s':'SOLUSDT','E':t+60000+extra,'k':{'s':'SOLUSDT','i':'1m','x':closed,'t':t,'T':t+59999,'o':'100','h':'103','l':'99','c':close,'v':'1','q':'101'}}
def accept(a,r,i):
 # Validate upstream schema and source identity before the anchor.
 P.validate(json.dumps(r),(r['E']+1)*1000000,100+i,T*1000000,100,i,(T-1)*1000000)
 return a.accept(r)
def reject(a,r,i,code):
 before=(a.first,a.latest_label,a.last_event,a.k,a.later)
 try:accept(a,r,i)
 except ValueError as e:check(str(e)==code)
 else:raise AssertionError('ACCEPTED_BAD_EVENT')
 check((a.first,a.latest_label,a.last_event,a.k,a.later)==before)
a=D.Anchor()
check(not accept(a,raw(0,120000),1))
# Both frames valid in source domain, but later label has earlier E.
reject(a,raw(1),2,'SOURCE_EVENT_ORDER')
a=D.Anchor()
check(not accept(a,raw(0),1))
check(accept(a,raw(1),2))
check(accept(a,raw(1),3)) # same E / identical closed replay continues to journal dedup
reject(a,raw(1,close='102'),4,'SOURCE_SAME_EVENT_CONFLICT')
check(accept(a,raw(1,1),5)) # same closed payload; newer E also replay
reject(a,raw(1),6,'SOURCE_EVENT_ORDER') # now earlier E after later label
check(accept(a,raw(2,closed=False),7))
check(accept(a,raw(2,1,closed=True),8))
check(a.last_event==raw(2,1)['E'])
out={'status':'PASS_R2_ALL_FRAME_EVENT_ORDER_SYNTHETIC_ONLY','checks':N,'market_requests':0,'ws_connections':0,'actual_orders':0,'economic_values_output':0}
D.save(B/'r2-controls-technical.json',out);print(json.dumps(out))

