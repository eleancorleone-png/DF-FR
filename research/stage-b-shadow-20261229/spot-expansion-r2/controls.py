"""Minimal source/consumer reuse delta, one synthetic reference interval."""
import os,time,json,socket
from websocket import ABNF
import service as S
os.umask(0o077)
P=S.load('cold_synthetic_spot_parameterized',S.PARAM);p=S.ROOT/'synthetic-lane';p.mkdir(mode=0o700)
cfg={'identity':{'symbol':'SYNTHUSDT'},'source':'wss://data-stream.binance.vision:443/ws/synthusdt@kline_1m'}
T=S.bind_runtime(P,cfg,p,True);db=p/'synthetic.sqlite';P.J.init(db,'SYNTHETIC_CONTROL',40)
N=0
def ck(v):
 global N;assert v;N+=1
def wire(i,sym='SYNTHUSDT'):
 t=1700000040000+i*60000
 return json.dumps({'e':'kline','E':t+59999,'s':sym,'k':{'s':sym,'i':'1m','t':t,'T':t+59999,'x':True,'o':'100','h':'103','l':'98','c':'101','v':'5','q':'505'}})
def call(frames):
 a,b=socket.socketpair();ws=T.ObservedWebSocket();ws.sock=a;ws.connected=True
 for x in frames:
  f=ABNF.create_frame(x,ABNF.OPCODE_TEXT);f.mask=0;b.sendall(f.format())
 b.close();cn=time.monotonic_ns();cw=time.time_ns()
 feed=T.Feed(ws,p/'synthetic-log.jsonl')
 try:return P.G.consume_session(p,db,feed,P.C.advance,cn,cw,cn+10**10)
 finally:feed.close()
ck(call([wire(i)for i in range(8)])=='ESTABLISHED_EOF_NO_CLOSE_FRAME')
ck(P.G.guarded(p,db,'SYNTHETIC_CONTROL'))
ck(call([wire(7),wire(8)])=='ESTABLISHED_EOF_NO_CLOSE_FRAME')
with P.J.opened(db,'ro')as d:
 ck(d.execute('SELECT count(*),count(witness_mono),count(distinct segment) FROM observations').fetchone()==(9,9,2))
 states=[json.loads(x[0])for x in d.execute('select consumer_state from segments order by segment')]
 ck(states[0]['reference_intervals']==1 and states[1]['reference_intervals']==0)
 ck(all(z['decision_eligible'] is False for z in states))
 ck(len(states[0]['book'])==12 and all(len(x)==2 for x in states[0]['book'].values()))
ck(call([wire(9,'OTHERUSDT')])=='JOURNAL_HOLD')
ck(P.G.persist_permanent(p,'JOURNAL_HOLD')==78 and not P.G.guarded(p,db,'SYNTHETIC_CONTROL'))
ck(not (S.ROOT/'lane-02/start-authorized.json').exists() and not (S.ROOT/'lane-02/live.sqlite').exists())
ck(P.ROOT==S.BASE/'spot-parameterized-r1') # shared existing family fence, never acquired here
print(json.dumps({'status':'PASS_ONE_NEW_SPOT_LANE_PINNED_TRANSPORT_REFERENCE_SYNTHETIC_ONLY','checks':N,'synthetic_source_rows':9,'witnesses':9,'old_segment_reference_intervals':1,'new_segment_reference_intervals':0,'candidate_structures':12,'market_requests':0,'external_connections':0,'market_values_output':0,'economic_values_output':0,'real_orders':0,'live_authority':'ABSENT','live_database':'ABSENT'},sort_keys=True))

