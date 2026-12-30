import sys, pathlib, importlib.util, json, os, dataclasses, time
P=pathlib.Path('/home/northstarlab/df-fr-market-scale-um-contract-20261230-private');D=pathlib.Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('cold_um',P/'um-contract.py');m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m)
p,u,S,B=m.modules();n=0
def ck(v):
 global n
 assert v
 n+=1
for f,h in {'um-contract.py':'9f9c8696ced35a5f2c7a1ace4d505edb48596e7734b25f4f43329c1b0a7ae2f9','controls.py':'4c1e8fac1266efd5757112035698a13bfff7f65eddcf5d3b8574024015cd4751','technical.json':'2edd49c92cd3b3a3e369f85668543e569f87f239c1ec47810550253652255282'}.items():ck(m.sha(P/f)==h)
def row(k,um=True,**kw):
 d={'symbol':k+'USDT','pair':k+'USDT','baseAsset':k,'quoteAsset':'USDT','marginAsset':'USDT','contractType':'PERPETUAL','underlyingType':'COIN','status':'TRADING','filters':[{'filterType':'PRICE_FILTER','minPrice':'0.1','maxPrice':'100','tickSize':'0.1'},{'filterType':'LOT_SIZE','minQty':'0.1','maxQty':'100','stepSize':'0.1'},{'filterType':'MIN_NOTIONAL','notional':'1'}]}
 if not um:d.pop('status');d.update(contractStatus='HALT',contractSize=100,marginAsset=k,quoteAsset='USD')
 return dict(d,**kw)
a=m.Stamp('UM',m.UM_GET,'c','b',10,20,110,120,200,True,'SYNTHETIC_CONTRACT_ONLY')
b=m.Stamp('CM',m.CM_GET,'c','b',30,40,130,140,200,True,'SYNTHETIC_CONTRACT_ONLY')
U={'symbols':[row('COLD1'),row('COLD2'),row('COLD3'),row('COLD4',status='HALT'),row('COLD5'),row('COLD6',filters=[{'filterType':'PRICE_FILTER','minPrice':'0.1','maxPrice':'100','tickSize':'0.1'},{'filterType':'LOT_SIZE','minQty':'0','maxQty':'100','stepSize':'0.1'},{'filterType':'MIN_NOTIONAL','notional':'1'}])]}
C={'symbols':[row('COLD1',False)]}
proof=m.bind_pair(S,U,a,C,b)
ck(not proof.valid('COLD1USDT',50,150,'b','c')) # halted CM still collision
ck(proof.valid('COLD2USDT',50,150,'b','c') and not proof.valid('COLD2USDT',50,150,'other','c'))
cfg=m.choose(p,u,S,U,proof,frozenset({'COLD5'}),30,50,150,'b','c')
ck([q['identity']['symbol'] for q in cfg]==['COLD2USDT','COLD3USDT']) # nontrade, bad qty and excluded rejected
R,consume=m.bind_routes(p,u,B,proof,cfg,'b','c')
q=R[0];T=1700000040000
def frame(st='omit'):
 raw={'e':'kline','E':T+60000,'s':q.symbol,'k':{'s':q.symbol,'t':T,'T':T+59999,'i':'1m','x':True,'o':'1','h':'2','l':'1','c':'2','v':'3','q':'4'}}
 if st!='omit':raw['st']=st
 return json.dumps({'stream':q.stream,'data':raw})
def reject(fn):
 try:fn()
 except ValueError:return True
 return False
ck(q.validate(frame(),150,50,0,0,1,0)[0] is not None)
ck(reject(lambda:q.validate(frame(True),150,50,0,0,1,0)))
ck(reject(lambda:q.validate(frame(),m.AGE+141,50,0,0,1,0)))
ck(consume(None,{'record_index':1,'session_id':'COLD'})['receipt']=={'record_index':1,'scope':'USDM_SOURCE_ONLY_NO_ECONOMICS'})
# Known synthetic trust gaps: pair does not bind exact raw metadata bytes;
# swapping a halted row to TRADING after pair bind admits it in choose.
U2={'symbols':[dict(z,status='TRADING') if z['symbol']=='COLD4USDT' else z for z in U['symbols']]}
cfg2=m.choose(p,u,S,U2,proof,frozenset({'COLD5'}),30,50,150,'b','c')
ck(any(q['identity']['symbol']=='COLD4USDT' for q in cfg2))
# Monotonic order can disagree with wall order under current synthetic predicate.
reverse=dataclasses.replace(b,start_wall=90,end_wall=100)
ck(m.bind_pair(S,U,a,C,reverse).valid('COLD2USDT',50,150,'b','c'))
old=[m.H/'df-fr-universe-public-snapshot-20261229-private/USDM_PERPETUAL-metadata.private.json',m.H/'df-fr-coinm-directory-20261229-private/cm-metadata.private.json']
ck(all(z.is_file() and time.time()-z.stat().st_mtime>7200 for z in old))
mark=m.MARK.read_text();ck(m.sha(m.MARK)==m.PINS[m.MARK] and "FIELD='MARK_INDEX_INDICATIVE_FUNDING'" in mark and "next_funding_ms" in mark and "HOLD_ABSOLUTE_CLOCK_UNVERIFIED" in mark)
out={'status':'PASS_SYNTHETIC_ONLY_LIVE_AUTHORITY_HOLD','checks':n,'synthetic_routes':len(R),'cm_halt_collision_rejected':True,'nontrade_invalid_qty_exclusions_rejected':True,'missing_st_allowed_only_given_pair':True,'swapped_metadata_accepted_synthetic_counterexample':True,'clock_order_disagreement_accepted_synthetic_counterexample':True,'old_catalogs_stale':True,'funding':'INDICATIVE_NOT_SETTLED','network_requests':0,'actual_source_values_read':0,'real_orders':0}
print(json.dumps(out,sort_keys=True))
with (D/'cold-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())

