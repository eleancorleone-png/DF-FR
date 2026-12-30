import sys,pathlib,json,os,ast
sys.path.insert(0,'/home/northstarlab/df-fr-market-scale-um-directory-r2-20261230-private')
import directory as d
D=pathlib.Path(__file__).resolve().parent;n=0
def ck(v):
 global n
 assert v
 n+=1
for k,v in {'directory.py':'f4a47c68a60a29ebe28f66fb68eeea4d6b950355ee8d367c3e8ddf54cef5c5ab','delta-controls.py':'91aace7d86f4547a179fd778a41d0231c42eddbb655d66a99fbf8a027e244909','delta-technical.json':'c0650bb0793a3782420f0968ccc44ebbec7cd9051935e0ad97ecb3fc29e37427'}.items():ck(d.sha(d.R/k)==v)
old=d.H/'df-fr-market-scale-um-directory-r1-20261230-private'
oldf={x.name:ast.dump(x) for x in ast.parse((old/'directory.py').read_text()).body if isinstance(x,ast.FunctionDef)}
newf={x.name:ast.dump(x) for x in ast.parse((d.R/'directory.py').read_text()).body if isinstance(x,ast.FunctionDef)}
for k in ('auth','exact_fetch','stamp_valid','pair_valid','capture_one','reason','collect_exclusions','save'):ck(oldf[k]==newf[k])
u,p,s,S,sp,c,P,snap=d.modules();pins,excluded=d.collect_exclusions(sp,c,P)
ck(len(pins)==9 and len(excluded)==41 and {q[:-4] for q in c.private(sp.R/'binding.private.json')['symbols']}<=excluded and c.FROZEN<=excluded)
ck(not d.urllib.request.getproxies())
ck(not any((d.R/x).exists() for x in ('directory-authorized.json','directory-attempt.json','UM-raw.private.json','CM-raw.private.json','batch-prelock.private.json','technical.json')))
ck(d.private(old/'technical.json')['requests']==1 and d.private(old/'technical.json')['status']=='HOLD_ACTUAL_DUAL_DIRECTORY_NO_RETRY')
ck(not any((old/x).exists() for x in ('CM-raw.private.json','CM-receipt.private.json','batch-prelock.private.json')))
def row(k,um=True):
 x={'symbol':k+'USDT','pair':k+'USDT','baseAsset':k,'quoteAsset':'USDT','marginAsset':'USDT','contractType':'PERPETUAL','underlyingType':'COIN','status':'TRADING','filters':[{'filterType':'PRICE_FILTER','minPrice':'0.1','maxPrice':'100','tickSize':'0.1'},{'filterType':'LOT_SIZE','minQty':'0.1','maxQty':'100','stepSize':'0.1'},{'filterType':'MIN_NOTIONAL','notional':'1'}]}
 if not um:x.pop('status');x.update(contractStatus='HALT',contractSize=100,marginAsset=k,quoteAsset='USD')
 return x
A='龍';B='Å';C='A\u030A'
ur={'symbols':[row(x) for x in ('COLD1','COLD2','COLD3',A,B,C)]}
cr={'symbols':[row(x,False) for x in ('COLD1',A,C)]}
us=d.full_symbols(u,S,ur,'UM');cs=d.full_symbols(u,S,cr,'CM')
ck(len(us)==6 and len(cs)==3 and us&cs=={'COLD1USDT',A+'USDT',C+'USDT'} and B+'USDT' not in cs)
conf,ut,ct,elig,overlap,uu,uc=d.select(u,p,s,S,json.dumps(ur,ensure_ascii=False).encode(),json.dumps(cr,ensure_ascii=False).encode(),set())
ck((ut,ct,elig,overlap,uu,uc)==(6,3,2,3,3,2) and [x['identity']['symbol'] for x in conf]==['COLD2USDT','COLD3USDT'])
# Existing role/duplicate schema still enforced, Unicode cannot bypass identity.
for obj,role in (({'symbols':[row(A),row(A)]},'UM'),({'symbols':[row(A,False)]},'UM'),({'symbols':[row(A+'\u200b')]},'UM')):
 try:d.full_symbols(u,S,obj,role)
 except ValueError:ck(True)
 else:ck(False)
# Current run entry malformed first UM body still stops, without any I/O.
orig={k:getattr(d,k) for k in ('private','collect_exclusions','save','capture_one','modules')}
try:
 d.private=lambda _:d.auth();d.collect_exclusions=lambda *_:({},set());d.modules=lambda:(u,p,s,S,sp,c,P,snap)
 calls=[];d.save=lambda f,x:calls.append(f.name)
 def capture(snap,role,url,epoch,boot):
  calls.append(role);return b'{"symbols":[]}',{}
 d.capture_one=capture
 v=d.run();ck(v['requests']==1 and calls==['directory-attempt.json','UM','technical.json'] and v['status']=='HOLD_ACTUAL_DUAL_DIRECTORY_NO_RETRY')
finally:
 for k,v in orig.items():setattr(d,k,v)
out={'status':'GO_NEW_INDEPENDENT_TWO_DIRECTORY_GETS_ONLY','checks':n,'full_unicode_membership_exact':True,'ascii_routes_only':True,'old_half_attempt_hold_preserved':True,'unchanged_http_authority':True,'prior_excluded_count':len(excluded),'source_identity_paths':len(pins),'actual_network_requests':0,'actual_market_values_read':0,'real_orders':0,'auth_created':0}
print(json.dumps(out,sort_keys=True))
with (D/'cold-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())

