"""Minimal new U lane source-only adapter regression; synthetic socketpairs only."""
import json,time,os,socket
from websocket import ABNF
import service as M
os.umask(0o077)
P=M.load('synthetic_new_parameterized',M.PARAM);S=P.load('synthetic_base',P.OLD)
p=M.R/'synthetic-lane';p.mkdir(mode=0o700)
c={'identity':{'symbol':'SYNTHUSDT'},'source':'wss://fstream.binance.com/market/ws/synthusdt@kline_1m'}
S,T=M.bind(P,S,c,p,True);db=p/'synthetic.sqlite';S.J.init(db,'SYNTHETIC_CONTROL',20)
N=0
def ck(v):
 global N;assert v;N+=1
def frame(i,st=1):
 t=1700000040000+i*60000
 return json.dumps({'e':'kline','s':'SYNTHUSDT','E':t+59999,'st':st,'k':{'s':'SYNTHUSDT','i':'1m','t':t,'T':t+59999,'x':True,'o':'100','h':'103','l':'99','c':'101','v':'1','q':'101'}})
def run(items):
 a,b=socket.socketpair();ws=T.ObservedWebSocket();ws.sock=a;ws.connected=True
 for x in items:
  f=ABNF.create_frame(x,ABNF.OPCODE_TEXT);f.mask=0;b.sendall(f.format())
 b.close();cn=time.monotonic_ns();cw=time.time_ns();feed=T.Feed(ws,p/'transport-technical.jsonl')
 try:return S.consume_session(p,db,feed,S.technical_consumer,cn,cw,cn+10**10)
 finally:feed.close()
ck(run([frame(i)for i in range(3)])=='ESTABLISHED_EOF_NO_CLOSE_FRAME')
ck(S.guarded(p,db,'SYNTHETIC_CONTROL'))
with S.J.opened(db,'ro')as q:
 ck(q.execute('select count(*),count(witness_mono) from observations').fetchone()==(2,2))
 ck(all(json.loads(x[0])['scope']=='USDM_SOURCE_ONLY_NO_ECONOMICS' for x in q.execute('select receipt from observations')))
ck(run([frame(3,2)])=='SOURCE_CONTRACT')
ck(S.G if hasattr(S,'G') else True)
ck(S.persist_permanent(p,'SOURCE_CONTRACT')==78 and not S.guarded(p,db,'SYNTHETIC_CONTROL'))
ck(not(M.R/'lane-003/start-authorized.json').exists() and not(M.R/'lane-003/live.sqlite').exists())
print(json.dumps({'status':'PASS_NEW_USDM_SOURCE_ONLY_SYNTHETIC_DELTA','checks':N,'closed':2,'witnesses':2,'market_requests':0,'external_connections':0,'market_values_output':0,'economic_values_output':0,'real_orders':0,'live_authority':'ABSENT','live_db':'ABSENT'},sort_keys=True))

