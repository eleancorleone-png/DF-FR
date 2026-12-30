import directory as d, json, os, time, hashlib, copy, types
from pathlib import Path
from email.message import Message
os.umask(0o077)
u,p,s,S,sp,c,P,snap=d.modules();n=0
def ck(x):
 global n
 assert x
 n+=1
def rejects(fn):
 try:fn()
 except ValueError:return True
 return False
def raw(k,um=True,**kw):
 x={'symbol':k+'USDT','pair':k+'USDT','baseAsset':k,'quoteAsset':'USDT','marginAsset':'USDT','contractType':'PERPETUAL','underlyingType':'COIN','status':'TRADING','filters':[{'filterType':'PRICE_FILTER','minPrice':'0.1','maxPrice':'100','tickSize':'0.1'},{'filterType':'LOT_SIZE','minQty':'0.1','maxQty':'100','stepSize':'0.1'},{'filterType':'MIN_NOTIONAL','notional':'1'}]}
 if not um:x.pop('status');x.update(contractStatus='HALT',contractSize=100,marginAsset=k,quoteAsset='USD')
 return dict(x,**kw)
ur=json.dumps({'symbols':[raw(q) for q in ('FIXA','FIXB','FIXC','FIXD','BTC')]}).encode();cr=json.dumps({'symbols':[raw('FIXA',False),raw('CMONLY',False)]}).encode()
def stamp(role,url,raw,sm,em,sw,ew,epoch='FIX-EPOCH'):
 return {'schema':'DF_FR_ACTUAL_DIRECTORY_RECEIPT_V1','scope':'ACTUAL_HTTP_COMPLETE_RESPONSE_ONLY','role':role,'endpoint':url,'epoch':epoch,'boot':'FIX-BOOT','start_mono':sm,'end_mono':em,'start_wall':sw,'end_wall':ew,'http_status':200,'complete_unfiltered_response':True,'raw_sha256':hashlib.sha256(raw).hexdigest(),'raw_bytes':len(raw)}
a=stamp('UM',d.UM_GET,ur,1,2,10,11);b=stamp('CM',d.CM_GET,cr,3,4,12,13)
ck(d.pair_valid(a,b,ur,cr,'FIX-EPOCH','FIX-BOOT',5,14))
for v in (dict(b,boot='OTHER'),dict(b,epoch='OTHER'),dict(b,complete_unfiltered_response=False),dict(b,start_wall=1,end_wall=2),dict(b,start_mono=2),dict(b,raw_sha256='0'*64),dict(b,endpoint=d.UM_GET)):
 ck(not d.pair_valid(a,v,ur,cr,'FIX-EPOCH','FIX-BOOT',5,14))
ck(not d.pair_valid(a,b,ur+b' ',cr,'FIX-EPOCH','FIX-BOOT',5,14))
ck(not d.pair_valid(a,b,ur,cr,'FIX-EPOCH','FIX-BOOT',d.AGE+3,14))
cfg,ut,ct,elig,overlap=d.select(u,p,s,S,ur,cr,{'FIXD'})
ck([q['identity']['symbol'] for q in cfg]==['FIXBUSDT','FIXCUSDT'] and (ut,ct,elig,overlap)==(5,2,2,1))
# Compare to fixed R1b pure algorithm on SAME independent fixture evidence.
sa=u.Stamp('UM',u.UM_GET,'clock','boot',1,2,10,11,200,True,'SYNTHETIC_CONTRACT_ONLY',hashlib.sha256(ur).hexdigest())
sb=u.Stamp('CM',u.CM_GET,'clock','boot',3,4,12,13,200,True,'SYNTHETIC_CONTRACT_ONLY',hashlib.sha256(cr).hexdigest())
proof=u.bind_pair(S,ur,sa,cr,sb)
ck(cfg==u.choose(p,s,S,ur,proof,frozenset({'FIXD'}),d.CAP,5,14,'boot','clock'))
# Actual local source exclusion only counts; raw identity values never output.
pins,excluded=d.collect_exclusions(sp,c,P);ck(len(pins)>=9 and len(excluded)>=11)
# No real opener is created: fake transport captures request arguments.
calls=[];real_open=d.urllib.request.build_opener;real_proxy=d.urllib.request.getproxies;real_signal=d.signal.signal;real_timer=d.signal.setitimer
class Resp:
 status=200
 def __enter__(self):return self
 def __exit__(self,*a):pass
 def geturl(self):return d.UM_GET
 def read(self,n):return ur
 headers=Message()
Resp.headers['Content-Type']='application/json';Resp.headers['Content-Length']=str(len(ur))
class Opener:
 def open(self,req,timeout):
  calls.append((req.full_url,req.get_method(),timeout));return Resp()
try:
 d.urllib.request.build_opener=lambda *args:Opener()
 d.urllib.request.getproxies=lambda:{}
 d.signal.signal=lambda *args:None;d.signal.setitimer=lambda *args:None
 ck(d.exact_fetch(snap,d.UM_GET)[0]==ur and calls==[(d.UM_GET,'GET',25)])
 ck(rejects(lambda:d.exact_fetch(snap,d.UM_GET+'?symbol=FIXAUSDT')) and len(calls)==1)
 Resp.headers.replace_header('Content-Length',str(len(ur)+1))
 ck(rejects(lambda:d.exact_fetch(snap,d.UM_GET)))
 Resp.headers.replace_header('Content-Length',str(len(ur)))
 d.urllib.request.getproxies=lambda:{'https':'fixture'}
 ck(rejects(lambda:d.exact_fetch(snap,d.UM_GET)) and len(calls)==2)
finally:
 d.urllib.request.build_opener=real_open;d.urllib.request.getproxies=real_proxy;d.signal.signal=real_signal;d.signal.setitimer=real_timer
# Actual run entry with every external call replaced by a no-I/O stub:
# no actual auth file, attempt file, source receipts or network in this control.
real={k:getattr(d,k) for k in ('private','collect_exclusions','save','capture_one')}
seen=[]
try:
 d.private=lambda f:d.auth()
 d.collect_exclusions=lambda *a:({},set())
 d.save=lambda f,x:seen.append(f.name)
 def fail(*args):seen.append(args[1]);raise ValueError('RESPONSE_SIZE')
 d.capture_one=fail
 out=d.run();ck(out['status']=='HOLD_ACTUAL_DUAL_DIRECTORY_NO_RETRY' and out['requests']==1 and seen==['directory-attempt.json','UM','technical.json'])
finally:
 for k,vv in real.items():setattr(d,k,vv)
ck(not any((d.R/x).exists() for x in ('directory-authorized.json','directory-attempt.json','UM-raw.private.json','CM-raw.private.json','batch-prelock.private.json','technical.json')))
out={'status':'PASS_ACTUAL_DIRECTORY_ENTRY_PREFLIGHT_ONLY','checks':n,'actual_source_identity_paths':len(pins),'actual_prior_excluded_bases':len(excluded),'source_code_sha256':d.sha(d.R/'directory.py'),'actual_market_requests':0,'actual_connection_requests':0,'real_orders':0,'authorization':'ABSENT','fixture_transport_only':True,'actual_directory_and_live_admission':'HOLD'}
d.save(d.R/'preflight-technical.json',out);print(json.dumps(out,sort_keys=True))
