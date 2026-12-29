"""Independent narrow CM directory review; no actual data or simulated source rerun."""
import hashlib,importlib.util,json,os
from pathlib import Path
R=Path(__file__).resolve().parent
expect={'cm-directory.py':'8da37ee56c14873364f2240ebacedb10f4819f1603cafe81a54ebe9cfb6a1477','protocol.json':'75262b3f4d0369e1c612df7612f2497a52dd15c447b8f89687b7075624cd181c','lock.json':'d5d6f42cb6332430acebc4da8b57f5613bfd1cb51472e9e41b8120fc04f302a7'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
N=0
def ck(v):
 global N
 assert v;N+=1
for f,h in expect.items():ck(sha(R/f)==h)
lock=json.loads((R/'lock.json').read_bytes())
ck(lock=={'code_sha256':sha(R/'cm-directory.py'),'protocol_sha256':sha(R/'protocol.json'),'mock_sha256':sha(R/'mock-technical.json')})
ck(not (R/'authorization.json').exists() and not (R/'attempt-reservation.json').exists())
s=importlib.util.spec_from_file_location('cm_cold',R/'cm-directory.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
os.umask(0o077);calls=[]
# Replace nested transport BEFORE any invocation: only records synthetic URL arguments.
def stub_fetch(url):calls.append(url);return b'{}',1
M.A.fetch=stub_fetch
def reject(url,code):
 before=len(calls)
 try:M.fetch(url)
 except M.Stop as e:ck(e.code==code and len(calls)==before)
 else:raise AssertionError('NETWORK_ALLOWLIST')
reject('https://other.invalid/dapi/v1/ticker/bookTicker?symbol=AAAUSD_PERP','ENDPOINT')
reject('https://dapi.binance.com/dapi/v1/account?symbol=AAAUSD_PERP','ENDPOINT')
for sym in ('BTCUSD_PERP','ETHUSD_PERP','SOLUSD_270326'):
 reject(M.BOOK+'?symbol='+sym,'FROZEN_OR_EXISTING')
reject(M.BOOK+'?symbol=AAAUSD_PERP&symbol=BBBUSD_PERP','ENDPOINT')
M.fetch(M.META);M.fetch(M.BOOK+'?symbol=AAAUSD_PERP');ck(calls==[M.META,M.BOOK+'?symbol=AAAUSD_PERP'])
NOW=1800000000000
def md(base,typ):
 return {'symbol':base+'USD'+('_PERP' if typ=='PERPETUAL' else '_270326'),'pair':base+'USD','baseAsset':base,'quoteAsset':'USD','marginAsset':base,'underlyingType':'COIN','contractType':typ,'contractStatus':'TRADING','contractSize':10,'onboardDate':NOW-100*M.DAY,'deliveryDate':NOW+90*M.DAY}
def enc(o):return json.dumps(o).encode()
a=md('AAA','PERPETUAL');a['contractSize']=True
try:M.normalize({'symbols':[a]},NOW)
except M.Stop as e:ck(e.code=='META_CONTRACT_TERMS')
else:raise AssertionError('BOOL_CONTRACT_SIZE')
a=md('AAA','PERPETUAL');a['marginAsset']='USDT';rows,x=M.normalize({'symbols':[a]},NOW);ck(rows==[] and x['nonmatching']==1)
a=md('AAA','PERPETUAL');b=md('BBB','CURRENT_QUARTER')
rows,_=M.normalize({'symbols':[a,b]},NOW);c=M.shortlist(rows)[0]
def book(x='AAAUSD_PERP',pair='AAAUSD',bid='500',ask='510'):return {'symbol':x,'pair':pair,'bidPrice':bid,'askPrice':ask,'bidQty':'1','askQty':'1','time':NOW}
m=M.bbo(book(),c,2,'C')
m2=M.bbo(book(bid='50',ask='51'),c,2,'C');ck(m['value']==m2['value'] and m['unit']=='BBO_SPREAD_BP' and m['currency']=='BP')
try:M.bbo(book(bid='510',ask='500'),c,2,'C')
except M.Stop as e:ck(e.code=='BBO_DOMAIN')
else:raise AssertionError('CROSSED_BBO')
# Failure of last allowed call prevents final proposal, no fourth request.
seq=[]
def get(u):
 seq.append(u)
 if len(seq)==1:return enc({'symbols':[a,b]}),1
 if len(seq)==2:return enc(book()),2
 raise M.Stop('HTTP_429')
r,z=M.run(get,now_ms=NOW);ck(r['requests']==len(seq)==3 and r['reason']=='HTTP_429' and z is None)
seq=[]
def stale(u):
 seq.append(u)
 if len(seq)==1:return enc({'symbols':[a,b]}),1
 if len(seq)==2:return enc(book()),2
 return enc(book('BBBUSD_270326','BBBUSD')),2
r,z=M.run(stale,now_ms=NOW);ck(r['requests']==len(seq)==3 and r['reason']=='PIT_RECEIPT_BOUND' and z is None)
ck(not (R/'authorization.json').exists() and not (R/'attempt-reservation.json').exists())
q={'status':'GO_BOUNDED_DIRECTORY_ONLY_COLD_PASS','checks':N,'actual_market_requests':0,'actual_ws_connections':0,'account_calls':0,'market_values_output':0,'data_hashes_output':0,'economic_values_output':0,'formal_qualification':'NOT_EVALUATED','real_source_activation':'SEPARATE_REVIEW_REQUIRED','quote_turnover':'UNKNOWN','max_actual_requests':3}
with (R/'independent-cold-technical.json').open('x') as f:json.dump(q,f,sort_keys=True);f.write('\n')
print(json.dumps(q))

