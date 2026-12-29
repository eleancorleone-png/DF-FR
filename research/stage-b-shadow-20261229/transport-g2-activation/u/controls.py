import os,json,time,socket,importlib.util,sqlite3
from pathlib import Path
R=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('recover_service',R/'recover-service.py');G=importlib.util.module_from_spec(sp);sp.loader.exec_module(G)
os.umask(0o077);N=0;T0=1700000040000
def ck(v):
 global N
 assert v;N+=1
def raw(n,sym):
 t=T0+n*60000
 return json.dumps({'e':'kline','s':sym,'E':t+60000,'k':{'s':sym,'i':'1m','x':True,'t':t,'T':t+59999,'o':'1','h':'2','l':'1','c':'2','v':'1','q':'2'}}).encode()
def session(S,T,p,db,sym,labels,policy=False):
 a,b=socket.socketpair()
 w=T.ObservedWebSocket();w.sock=a;w.connected=True;w.settimeout(1)
 try:
  for i in labels:b.sendall(S.websocket.ABNF(fin=1,opcode=S.websocket.ABNF.OPCODE_TEXT,mask_value=0,data=raw(i,sym)).format())
  if policy:b.sendall(S.websocket.ABNF(fin=1,opcode=S.websocket.ABNF.OPCODE_CLOSE,mask_value=0,data=(1008).to_bytes(2,'big')).format())
  b.close()
  n=time.monotonic_ns();return S.consume_session(p,db,T.Feed(w,p/'transport-failures.jsonl'),S.technical_consumer,n,time.time_ns(),n+10**10)
 finally:
  w.shutdown()
  b.close()
for mode,sym in [('sol','SOLUSDT'),('lane-002','TESTXUSDT')]:
 p=R/('synthetic-'+mode);p.mkdir(mode=0o700)
 fixture={'identity':{'symbol':sym},'source':'wss://fstream.binance.com/market/ws/'+sym.lower()+'@kline_1m'}
 S,T=G.bind(mode,p,fixture=fixture)
 d=p/'synthetic.sqlite';S.J.init(d,'SYNTHETIC_CONTROL',20)
 ck(session(S,T,p,d,sym,[0,1,2])=='ESTABLISHED_EOF_NO_CLOSE_FRAME')
 ck(S.guarded(p,d,'SYNTHETIC_CONTROL'))
 ck(session(S,T,p,d,sym,[2,3,4])=='ESTABLISHED_EOF_NO_CLOSE_FRAME')
 with S.J.opened(d,'ro') as q:
  ck(q.execute('SELECT count(*),count(witness_mono) FROM observations').fetchone()==(4,4))
  ck(q.execute('SELECT last_index FROM segments ORDER BY segment').fetchall()==[(2,),(2,)])
 ck(session(S,T,p,d,sym,[4,5],policy=True)=='EXPLICIT_CLOSE_HOLD')
 ck(S.persist_permanent(p,'EXPLICIT_CLOSE_HOLD')==78 and not S.guarded(p,d,'SYNTHETIC_CONTROL'))
 logs=[json.loads(x) for x in (p/'transport-failures.jsonl').read_text().splitlines()]
 ck(len(logs)==3 and [x['category'] for x in logs]==['ESTABLISHED_EOF_NO_CLOSE_FRAME','ESTABLISHED_EOF_NO_CLOSE_FRAME','EXPLICIT_CLOSE_HOLD'])
 ck(all(set(x)=={'schema','category','exception_class','close_kind'} for x in logs))
 ck(logs[-1]['close_kind'] in ('POLICY_OR_TRY_LATER','ACK_FAILED_STATUS_UNKNOWN'))
out={'status':'PASS_SHARED_TRANSPORT_G2_USDM_TWO_LANES_SOCKETPAIR_ONLY','checks':N,'synthetic_lanes':2,'actual_market_requests':0,'actual_network_connections':0,'economic_calculations':0,'real_orders':0,'old_holds_modified':False}
with (R/'controls-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out))

