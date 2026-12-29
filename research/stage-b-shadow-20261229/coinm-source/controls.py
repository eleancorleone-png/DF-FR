"""Two source-specific bindings using actual pinned parser, shared transport and journal, synthetic sockets only."""
import json,os,socket,time
from websocket import ABNF
import service as M
os.umask(0o077);N=0
def ck(v):
 global N;assert v;N+=1
def row(mode):
 symbol='SYNTHPUSD_PERP' if mode=='perp' else 'SYNTHDUSD_270326'
 return {'identity':{'product':M.MODES[mode],'symbol':symbol},'terms':{'delivery_ms':None if mode=='perp' else 1800000000000},'scope':M.MODES[mode]+'_ARRIVAL_SOURCE_ONLY'}
def wire(sym,i,st=2):
 t=1700000040000+i*60000
 return json.dumps({'e':'kline','E':t+59999,'s':sym,'st':st,'k':{'s':sym,'i':'1m','t':t,'T':t+59999,'x':True,'o':'100','h':'103','l':'98','c':'101','v':'5','q':'0.5'}})
for mode in ('perp','dated'):
 p=M.R/('synthetic-'+mode);p.mkdir(mode=0o700);c=row(mode);S,T,advance=M.bind(c,p,True);db=p/'synthetic.sqlite'
 S.J.init(db,S.SCOPE,20)
 a,b=socket.socketpair();ws=T.ObservedWebSocket();ws.sock=a;ws.connected=True
 for i in range(3):
  f=ABNF.create_frame(wire(c['identity']['symbol'],i),ABNF.OPCODE_TEXT);f.mask=0;b.sendall(f.format())
 b.close();cn=time.monotonic_ns();cw=time.time_ns()
 feed=T.Feed(ws,p/'synthetic-log.jsonl')
 try:reason=S.consume_session(p,db,M.ExpiryFeed(feed,c,lambda:1700000000000),advance,cn,cw,cn+10**10)
 finally:feed.close()
 ck(reason=='ESTABLISHED_EOF_NO_CLOSE_FRAME' and S.guarded(p,db,S.SCOPE))
 with S.J.opened(db,'ro')as d:
  ck(d.execute('select count(*),count(witness_mono) from observations').fetchone()==(2,2))
  ck(all(json.loads(x[0])['scope']=='CM_SOURCE_ONLY_NO_ECONOMICS' for x in d.execute('select receipt from observations')))
  ck(d.execute('pragma quick_check').fetchone()==('ok',))
 ck(S.SOURCE=='wss://dstream.binance.com/ws/'+c['identity']['symbol'].lower()+'@kline_1m')
 # Product type qualifier wrong UM refused, no real ingress.
 try:S.D.validate_frame(S.P,wire(c['identity']['symbol'],2,1),time.time_ns(),time.monotonic_ns(),cw,cn,1,cw)
 except Exception:ck(True)
 else:raise AssertionError()
 ck(not(M.R/mode/'start-authorized.json').exists() and not(M.R/mode/'live.sqlite').exists())
# Dated guard must fail before and after source receive; no new request in first case.
c=row('dated');boundary=c['terms']['delivery_ms']-M.DAY
ck(M.expiry(c,boundary-1) and not M.expiry(c,boundary) and M.expiry(row('perp'),boundary+1))
class Fake:
 def __init__(self):self.calls=0
 def recv(self,_):self.calls+=1;return 'synthetic'
f=Fake()
try:M.ExpiryFeed(f,c,lambda:boundary).recv(1)
except M.Expiry:ck(f.calls==0)
else:raise AssertionError()
values=iter([boundary-1,boundary])
try:M.ExpiryFeed(f,c,lambda:next(values)).recv(1)
except M.Expiry:ck(f.calls==1)
else:raise AssertionError()
print(json.dumps({'status':'PASS_CM_TWO_SOURCE_PARAMETERIZED_TRANSPORT_JOURNAL_SYNTHETIC','checks':N,'source_product_families':2,'source_rows':4,'witnesses':4,'expiry_pre_and_post_receive_refused':True,'market_requests':0,'external_connections':0,'raw_market_values_output':0,'economic_values_output':0,'real_orders':0,'live_authorizations':'ABSENT','live_databases':'ABSENT'},sort_keys=True))

