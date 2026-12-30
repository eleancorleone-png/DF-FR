import bounded as b, json, os
from pathlib import Path
os.umask(0o077)
n=0
def ck(x):
 global n
 assert x;n+=1
def rejects(f,exc=ValueError):
 try:f()
 except exc:return True
 return False
ck(b.guard_fields({'s':'FIXUSDT'},'FIXUSDT'))
ck(b.guard_fields({'s':'FIXUSDT','st':1},'FIXUSDT'))
for st in (True,2,'1',None):ck(not b.guard_fields({'s':'FIXUSDT','st':st},'FIXUSDT'))
ck(not b.guard_fields({'s':'OTHER','st':1},'FIXUSDT'))
class Feed:
 def __init__(self):self.calls=0
 def recv(self,timeout):self.calls+=1;return 'fixture'
def mono(v):
 it=iter(v);return lambda:next(it)
f=Feed();ck(b.bounded_recv(f,100,lambda:100,mono([90,99]))=='fixture')
f=Feed();ck(rejects(lambda:b.bounded_recv(f,100,lambda:100,mono([90,100])),b.Deadline) and f.calls==1)
f=Feed();ck(rejects(lambda:b.bounded_recv(f,100,lambda:100,mono([100])),b.Deadline) and f.calls==0)
# Real directory only local readback and safe count; no raw/symbol output.
d,u,p,s,S,P,j,B,t,cfg,a,z,us,cs,old=b.verify()
ck(len(cfg)==10 and len(us)==983 and len(cs)==30)
ck(not any((b.R/x).exists()for x in ('start-authorized.json','run-attempt.json','technical.json')))
# Exact existing UM parser with artificial symbol and proof, not actual price.
from types import SimpleNamespace
dummy=SimpleNamespace(boot=lambda:'fixture')
x={'boot':'fixture','end_mono':1,'end_wall':2}; y={'boot':'fixture','end_mono':2,'end_wall':3}
parse=b.route_parser(p,s,'FIXUSDT',frozenset({'FIXUSDT','中USDT'}),frozenset({'另USDT'}),dummy,x,y)
frame=json.dumps({'e':'kline','E':1700000100000,'s':'FIXUSDT','k':{'s':'FIXUSDT','t':1700000040000,'T':1700000099999,'i':'1m','x':True,'o':'1','h':'2','l':'1','c':'2','v':'3','q':'4'}})
ck(parse('FIXUSDT',frame,4,3,0,0,1,0)[0] is not None)
ck(rejects(lambda:parse('FIXUSDT',frame,b.AGE+3,b.AGE+4,0,0,1,0)))
bad=b.route_parser(p,s,'FIXUSDT',frozenset({'FIXUSDT'}),frozenset({'FIXUSDT'}),dummy,x,y)
ck(rejects(lambda:bad('FIXUSDT',frame,4,3,0,0,1,0)))
out={'status':'PASS_UM_ACTUAL_PAIR_READBACK_AND_BOUNDED_GUARDS_ONLY','checks':n,'selected':len(cfg),'remaining_seconds':int(b.age_left(d,a,z)/1e9),'actual_market_requests':0,'actual_connection_requests':0,'real_orders':0,'code_sha256':b.sha(b.R/'bounded.py')}
d.save(b.R/'preflight-technical.json',out);print(json.dumps(out,sort_keys=True))
