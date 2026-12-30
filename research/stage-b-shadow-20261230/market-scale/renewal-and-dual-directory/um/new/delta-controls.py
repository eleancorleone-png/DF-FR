import directory as d, json, os, unicodedata
from pathlib import Path
os.umask(0o077)
u,p,s,S,sp,c,P,snap=d.modules();n=0
def ck(x):
 global n
 assert x
 n+=1
def rejects(f):
 try:f()
 except ValueError:return True
 return False
def row(k,um=True,**kw):
 x={'symbol':k+'USDT','pair':k+'USDT','baseAsset':k,'quoteAsset':'USDT','marginAsset':'USDT','contractType':'PERPETUAL','underlyingType':'COIN','status':'TRADING','filters':[{'filterType':'PRICE_FILTER','minPrice':'0.1','maxPrice':'100','tickSize':'0.1'},{'filterType':'LOT_SIZE','minQty':'0.1','maxQty':'100','stepSize':'0.1'},{'filterType':'MIN_NOTIONAL','notional':'1'}]}
 if not um:x.pop('status');x.update(contractStatus='HALT',contractSize=100,marginAsset=k,quoteAsset='USD')
 return dict(x,**kw)
uni='中';composed='É';decomposed='E\u0301'
a={'symbols':[row(q) for q in ('FIXA','FIXB','FIXC',uni,composed,decomposed)]};b={'symbols':[row('FIXA',False),row(uni,False),row(decomposed,False)]}
ck(rejects(lambda:u.all_symbols(a,'UM',S)))
us=d.full_symbols(u,S,a,'UM');cs=d.full_symbols(u,S,b,'CM')
ck(us==frozenset(q['symbol'] for q in a['symbols']))
ck(cs==frozenset(q['symbol'] for q in b['symbols']))
ck(us&cs=={'FIXAUSDT',uni+'USDT',decomposed+'USDT'})
ck(composed+'USDT' in us and composed+'USDT' not in cs and composed!=decomposed and unicodedata.normalize('NFC',decomposed)==composed)
for bad in ('','A\x00USDT','A\u200BUSDT','A\ud800USDT','X'*97):
 ck(rejects(lambda:d.full_symbols(u,S,{'symbols':[row('FIX',symbol=bad)]},'UM')))
ck(rejects(lambda:d.full_symbols(u,S,{'symbols':[row(uni),row(uni)]},'UM')))
ck(rejects(lambda:d.full_symbols(u,S,{'symbols':[row(uni,False)]},'UM')))
ck(rejects(lambda:d.full_symbols(u,S,{'symbols':[row(uni)]},'CM')))
rawa=json.dumps(a,ensure_ascii=False).encode();rawb=json.dumps(b,ensure_ascii=False).encode()
cfg,ut,ct,elig,overlap,uu,uc=d.select(u,p,s,S,rawa,rawb,set())
ck([x['identity']['symbol'] for x in cfg]==['FIXBUSDT','FIXCUSDT'] and (ut,ct,elig,overlap,uu,uc)==(6,3,2,3,3,2))
# Actual old response is used solely for local forensic full-set validation.
# No CM requests, routes, prelocks, candidate selection or actual values.
old=d.H/'df-fr-market-scale-um-directory-r1-20261230-private'
report=d.private(old/'technical.json');ck(report['status']=='HOLD_ACTUAL_DUAL_DIRECTORY_NO_RETRY' and report['requests']==1)
ck(not any((old/x).exists() for x in ('CM-raw.private.json','CM-receipt.private.json','batch-prelock.private.json')))
oldraw=(old/'UM-raw.private.json').read_bytes();oldobj=u.full_raw(oldraw)
ck(rejects(lambda:u.all_symbols(oldobj,'UM',S)))
allset=d.full_symbols(u,S,oldobj,'UM');badset={x for x in allset if not S.SYM.fullmatch(x)}
ck(len(allset)==983 and len(badset)==5)
ck(all(any(unicodedata.category(x).startswith('L') and ord(x)>127 for x in q) for q in badset))
ck(all(row['status']=='TRADING' for row in oldobj['symbols'] if row['symbol'] in badset))
ck(not any((d.R/x).exists() for x in ('directory-authorized.json','directory-attempt.json','UM-raw.private.json','CM-raw.private.json','batch-prelock.private.json','technical.json')))
res={'status':'PASS_UTF8_DIRECTORY_MEMBERSHIP_DELTA_ONLY','checks':n,'old_directory_members':len(allset),'old_directory_unsupported_stream_symbols':len(badset),'old_failed_attempt_requests':1,'old_second_request':0,'old_raw_used_for_candidate_prelock':False,'actual_new_requests':0,'actual_connections':0,'real_orders':0,'actual_new_directory_authority':'HOLD','source_sha256':d.sha(d.R/'directory.py')}
d.save(d.R/'delta-technical.json',res);print(json.dumps(res,sort_keys=True))
