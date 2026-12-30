import os,sys,json,importlib.util,dataclasses,copy,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('um_contract_r1',R/'um-contract.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
p,s,S,B=m.modules();n=0
def ck(x):
 global n
 assert x
 n+=1
def rejects(f):
 try:f()
 except ValueError:return True
 return False
def row(k,um=True,**kw):
 sym=k+'USDT'
 base={'symbol':sym,'pair':sym,'baseAsset':k,'quoteAsset':'USDT','marginAsset':'USDT','contractType':'PERPETUAL','underlyingType':'COIN','status':'TRADING','filters':[{'filterType':'PRICE_FILTER','minPrice':'0.1','maxPrice':'100','tickSize':'0.1'},{'filterType':'LOT_SIZE','minQty':'0.1','maxQty':'100','stepSize':'0.1'},{'filterType':'MIN_NOTIONAL','notional':'1'}]}
 if not um:base.pop('status');base.update(contractStatus='HALT',contractSize=100,marginAsset=k,quoteAsset='USD')
 return dict(base,**kw)
u={'symbols':[row('FIXA',status='HALT'),row('FIXB'),row('FIXC')]}
v={'symbols':[row('CMONLY',False)]}
ur=json.dumps(u,indent=1).encode();vr=json.dumps(v,indent=1).encode()
a=m.Stamp('UM',m.UM_GET,'clock','boot',1,2,10,11,200,True,'SYNTHETIC_CONTRACT_ONLY',hashlib.sha256(ur).hexdigest())
b=m.Stamp('CM',m.CM_GET,'clock','boot',3,4,12,13,200,True,'SYNTHETIC_CONTRACT_ONLY',hashlib.sha256(vr).hexdigest())
proof=m.bind_pair(S,ur,a,vr,b)
choose=lambda raw=ur,pr=proof:m.choose(p,s,S,raw,pr,frozenset(),3,5,14,'boot','clock')
cfg=choose()
ck([x['identity']['symbol']for x in cfg]==['FIXBUSDT','FIXCUSDT'])
# R0 specific mutation: same symbol set, changed trading status.
altered=copy.deepcopy(u);altered['symbols'][0]['status']='TRADING';ar=json.dumps(altered,indent=1).encode()
ck({x['symbol']for x in altered['symbols']}=={x['symbol']for x in u['symbols']})
ck(rejects(lambda:choose(ar)))
ck(rejects(lambda:choose(ar,dataclasses.replace(proof,um_raw=ar))))
ck(rejects(lambda:m.bind_pair(S,ar,a,vr,b)))
ck(rejects(lambda:choose(json.dumps(u,separators=(',',':')).encode())))
ck(rejects(lambda:choose(pr=dataclasses.replace(proof,um_raw=ar))))
ck(rejects(lambda:choose(pr=dataclasses.replace(proof,cm_raw=b'{"symbols":[]}'))))
# Original exact bytes plus altered raw proof still must regenerate config,
# including filter semantics and exact validated metadata.
for key,val in [('status','HALT'),('marginAsset','BTC')]:
 c=copy.deepcopy(cfg);c[0]['metadata'][key]=val
 ck(rejects(lambda:m.bind_routes(p,s,S,B,proof,c,frozenset(),3,5,14,'boot','clock')))
c=copy.deepcopy(cfg);c[0]['metadata']['filters'][0]['tickSize']='0.2'
ck(rejects(lambda:m.bind_routes(p,s,S,B,proof,c,frozenset(),3,5,14,'boot','clock')))
ck(rejects(lambda:m.bind_routes(p,s,S,B,proof,cfg,frozenset({'FIXB'}),3,5,14,'boot','clock')))
routes,advance=m.bind_routes(p,s,S,B,proof,cfg,frozenset(),3,5,14,'boot','clock')
ck(len(routes)==2 and advance is s.technical_consumer)
# Reverse wall while mono advances: R0's independent ORs accepted this.
rb=dataclasses.replace(b,start_wall=1,end_wall=2)
ck(a.end_mono<=rb.start_mono and rb.end_wall<=a.start_wall)
ck(rejects(lambda:m.bind_pair(S,ur,a,vr,rb)))
# Reverse BOTH clocks is valid serial acquisition, still same epoch and bounded.
rb=dataclasses.replace(b,start_mono=0,end_mono=0,start_wall=1,end_wall=2)
ck(m.bind_pair(S,ur,a,vr,rb).proof.unique_um('FIXBUSDT',5,'clock'))
ck(rejects(lambda:m.bind_pair(S,ur,a,vr,dataclasses.replace(b,start_mono=2))))
ck(rejects(lambda:m.bind_pair(S,b'{"symbols":[],"symbols":[]}',a,vr,b)))
ck(rejects(lambda:m.bind_pair(S,{'symbols':[]},a,vr,b)))
# No actual authority, proof accepts synthetic-only receipts.
ck(rejects(lambda:m.bind_pair(S,ur,dataclasses.replace(a,scope='ACTUAL'),vr,b)))
v={'status':'PASS_UM_R1_RAW_AND_CLOCK_DELTA_SYNTHETIC_ONLY','checks':n,'r0_same_symbol_mutation_reproduced':'REJECTED_R1','r0_opposite_clock_order_reproduced':'REJECTED_R1','synthetic_routes':len(routes),'live_directory_authority':'HOLD','actual_network_requests':0,'actual_connection_requests':0,'real_orders':0,'source_sha256':m.sha(R/'um-contract.py')}
os.umask(0o077)
with (R/'delta-technical.json').open('x') as f:json.dump(v,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(v,sort_keys=True))
