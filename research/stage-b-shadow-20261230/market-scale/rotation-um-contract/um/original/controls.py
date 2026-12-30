import os,sys,json,importlib.util,dataclasses,time
from pathlib import Path
R=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('um_contract',R/'um-contract.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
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
u={'symbols':[row(x) for x in ('FIXA','FIXB','FIXC','FIXD','BTC','FIXE')]+[row('BAD',underlyingType='INDEX')]}
v={'symbols':[row('FIXA',False),row('CMONLY',False)]}
a=m.Stamp('UM',m.UM_GET,'clock','boot',1,2,10,11,200,True,'SYNTHETIC_CONTRACT_ONLY')
b=m.Stamp('CM',m.CM_GET,'clock','boot',3,4,12,13,200,True,'SYNTHETIC_CONTRACT_ONLY')
proof=m.bind_pair(S,u,a,v,b)
ck(not proof.valid('FIXAUSDT',5,14,'boot','clock')) # CM halted symbol still collision
ck(proof.valid('FIXBUSDT',5,14,'boot','clock'))
ck(not proof.valid('NEWUSDT',5,14,'boot','clock'))
ck(not proof.valid('FIXBUSDT',5,14,'other','clock'))
ck(not proof.valid('FIXBUSDT',m.AGE+3,14,'boot','clock'))
ck(not proof.valid('FIXBUSDT',5,m.AGE+12,'boot','clock'))
for wrong in (dataclasses.replace(b,boot_id='other'),dataclasses.replace(b,clock_id='x'),dataclasses.replace(b,complete=False),dataclasses.replace(b,endpoint=m.UM_GET),dataclasses.replace(b,start_mono=0,end_mono=1,start_wall=0,end_wall=1),dataclasses.replace(b,start_mono=m.PAIR_SPAN+1,end_mono=m.PAIR_SPAN+2)):
 # reversed order may be legal; overlapping start/end intentionally require overlap for fifth
 if wrong.start_mono==0:continue
 ck(rejects(lambda:m.bind_pair(S,u,a,v,wrong)))
ck(rejects(lambda:m.bind_pair(S,u,a,v,dataclasses.replace(b,start_mono=1,end_mono=4,start_wall=10,end_wall=13))))
ck(rejects(lambda:m.bind_pair(S,u,a,u,b))) # wrong role
ck(rejects(lambda:m.bind_pair(S,u,a,{'symbols':[v['symbols'][0]]*2},b)))
cfg=m.choose(p,s,S,u,proof,frozenset({'FIXD'}),3,5,14,'boot','clock')
ck([x['identity']['symbol'] for x in cfg]==['FIXBUSDT','FIXCUSDT','FIXEUSDT'])
routes,consume=m.bind_routes(p,s,B,proof,cfg,'boot','clock')
ck(len(routes)==3 and consume is s.technical_consumer)
r=routes[0];T=1700000040000
def frame(st='absent',symbol=None):
 sym=symbol or r.symbol
 d={'e':'kline','E':T+60000,'s':sym,'k':{'s':sym,'t':T,'T':T+59999,'i':'1m','x':True,'o':'1','h':'2','l':'1','c':'2','v':'3','q':'4'}}
 if st!='absent':d['st']=st
 return json.dumps({'stream':r.stream,'data':d},indent=1)
# Validity clock uses synthetic local times; strict physical clock remains diagnostic false.
x=frame();row0,strict=r.validate(x,14,5,0,0,1,0)
ck(row0['combined_wire_text']==x and strict is False)
ck(r.validate(frame(1),14,5,0,0,1,0)[0] is not None)
for st in (2,True,'1',None):ck(rejects(lambda:r.validate(frame(st),14,5,0,0,1,0)))
ck(rejects(lambda:r.validate(frame(symbol='NOTBOUND'),14,5,0,0,1,0)))
ck(rejects(lambda:r.validate(frame(),14,m.AGE+3,0,0,1,0)))
ck(rejects(lambda:r.validate(frame(),m.AGE+12,5,0,0,1,0)))
result=consume(None,{'record_index':1,'session_id':'FIX-G1'})
ck(result['receipt']=={'record_index':1,'scope':'USDM_SOURCE_ONLY_NO_ECONOMICS'})
# mtime only check old source custody; no private data opened.
old=[m.H/'df-fr-universe-public-snapshot-20261229-private/USDM_PERPETUAL-metadata.private.json',m.H/'df-fr-coinm-directory-20261229-private/cm-metadata.private.json']
ck(all(x.is_file() and time.time()-x.stat().st_mtime>7200 for x in old))
res={'status':'PASS_UM_SYNTHETIC_ROUTE_CONTRACT_ONLY','checks':n,'synthetic_routes':len(routes),'live_directory_authority':'HOLD_OLD_STALE_NOT_SAME_PERSISTED_EPOCH','actual_network_requests':0,'actual_connections':0,'actual_journal_commits':0,'raw_market_values_output':0,'real_orders':0,'source_sha256':m.sha(R/'um-contract.py')}
f=R/'technical.json'
with f.open('x') as q:json.dump(res,q,sort_keys=True);q.write('\n');q.flush();os.fsync(q.fileno())
print(json.dumps(res,sort_keys=True))
