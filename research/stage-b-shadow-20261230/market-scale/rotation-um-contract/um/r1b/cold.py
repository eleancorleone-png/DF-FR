import sys,pathlib,importlib.util,json,hashlib,dataclasses,os
P=pathlib.Path('/home/northstarlab/df-fr-market-scale-um-contract-r1b-20261230-private');D=pathlib.Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('cold_um_r1b',P/'um-contract.py');m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m)
p,u,S,B=m.modules();n=0
def ck(x):
 global n
 assert x
 n+=1
for k,v in {'um-contract.py':'aa7ce1d8dd8d629f60acf2992b296734a9b6e0d97b547c0990158bc0b2197da5','delta-controls.py':'3caebdec0cb05597c0b863c92748b41e95420fb10364fb90041e27f0f9025fa0','delta-technical.json':'af875419666351376d7e4c7da55deafd5d094cbc33dafeb7dbf5ec639bacbb08'}.items():ck(m.sha(P/k)==v)
def row(k,halt=False):
 return {'symbol':k+'USDT','pair':k+'USDT','baseAsset':k,'quoteAsset':'USDT','marginAsset':'USDT','contractType':'PERPETUAL','underlyingType':'COIN','status':'HALT' if halt else 'TRADING','filters':[{'filterType':'PRICE_FILTER','minPrice':'0.1','maxPrice':'100','tickSize':'0.1'},{'filterType':'LOT_SIZE','minQty':'0.1','maxQty':'100','stepSize':'0.1'},{'filterType':'MIN_NOTIONAL','notional':'1'}]}
U={'symbols':[row('COLD1'),row('COLD2'),row('COLD3',True)]}
C={'symbols':[{'symbol':'NOOTHER','baseAsset':'NONE','quoteAsset':'USD','marginAsset':'NONE','contractType':'PERPETUAL','contractStatus':'HALT','contractSize':100}]}
raw=lambda v:json.dumps(v,sort_keys=True).encode()
ur,cr=raw(U),raw(C);sha=lambda x:hashlib.sha256(x).hexdigest()
a=m.Stamp('UM',m.UM_GET,'c','b',10,20,110,120,200,True,'SYNTHETIC_CONTRACT_ONLY',sha(ur))
b=m.Stamp('CM',m.CM_GET,'c','b',30,40,130,140,200,True,'SYNTHETIC_CONTRACT_ONLY',sha(cr))
proof=m.bind_pair(S,ur,a,cr,b)
choose=lambda raw,proof:m.choose(p,u,S,raw,proof,frozenset(),30,50,150,'b','c')
ck(len(choose(ur,proof))==2)
def reject(fn):
 try:fn()
 except ValueError:return True
 return False
U['symbols'][-1]['status']='TRADING';alt=raw(U)
ck(reject(lambda:choose(alt,proof)))
ck(reject(lambda:m.bind_pair(S,alt,a,cr,b)))
ck(reject(lambda:m.bind_pair(S,ur,a,cr,dataclasses.replace(b,start_wall=90,end_wall=100))))
ck(reject(lambda:m.bind_pair(S,ur,a,cr,dataclasses.replace(b,start_wall=120))))
ck(reject(lambda:m.bind_pair(S,ur,dataclasses.replace(a,scope='ACTUAL'),cr,b)))
# Self-issued synthetic rehash is still possible but never live authority.
syn=m.bind_pair(S,alt,dataclasses.replace(a,raw_sha256=sha(alt)),cr,b)
ck(len(choose(alt,syn))==3)
# configurations independently rebound to exact selected bytes
orig=choose(ur,proof);orig[0]['metadata']['filters'][1]['stepSize']='0.2'
ck(reject(lambda:m.bind_routes(p,u,S,B,proof,orig,frozenset(),30,50,150,'b','c')))
out={'status':'PASS_R1B_DELTA_SYNTHETIC_ONLY_LIVE_HOLD','checks':n,'old_same_symbol_mutation_rejected':True,'old_clock_order_disagreement_rejected':True,'caller_rehash_is_synthetic_only':True,'live_scope_self_issued_rejected':True,'network_requests':0,'market_values_read':0,'real_orders':0}
print(json.dumps(out,sort_keys=True))
with (D/'cold-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())

