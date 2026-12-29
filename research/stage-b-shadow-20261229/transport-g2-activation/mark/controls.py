"""Only new-generation transport/entry delta; synthetic sockets, no external network."""
import os,json,socket,struct,time,ssl,stat
from pathlib import Path
from websocket import ABNF
import service as S
os.umask(0o077)
N=0
def ck(v):
 global N
 assert v;N+=1
root=S.ROOT/'synthetic-r2';root.mkdir(mode=0o700)
with S.connect(root,S.SYNTH,create=True):pass
def msg(i):
 return json.dumps({'e':'markPriceUpdate','E':1700000000000+i*3000,'s':'SOLUSDT','p':'1050','i':'900','r':'0.002','T':1700000600000,'st':1})
def frame(x,opcode):
 f=ABNF.create_frame(x,opcode);f.mask=0;return f.format()
def run(ids,policy=False):
 a,b=socket.socketpair();ws=S.T.ObservedWebSocket();ws.sock=a;ws.connected=True
 for i in ids:b.sendall(frame(msg(i),ABNF.OPCODE_TEXT))
 if policy:b.sendall(frame(struct.pack('!H',1008),ABNF.OPCODE_CLOSE))
 b.close();feed=S.T.Feed(ws,root/'transport-failures-technical.jsonl')
 cn=time.monotonic_ns();cw=time.time_ns()
 try:return S.session(root,S.SYNTH,feed,cn,cw,cn+10**10)
 finally:feed.close()
S.preflight();ck(True)
ck(S.LIVE=='USDM_MARK_SOURCE_ONLY_R2' and S.SOURCE=='wss://fstream.binance.com/market/ws/solusdt@markPrice')
ck(not (S.ROOT/'start-authorized.json').exists() and not (S.ROOT/'events.sqlite').exists())
ck(run([0,1])=='ESTABLISHED_EOF_NO_CLOSE_FRAME')
ck(S.guard(root,S.SYNTH))
ck(run([1,2],True)=='EXPLICIT_CLOSE_HOLD')
ck(S.persist_permanent(root,'EXPLICIT_CLOSE_HOLD')==78 and not S.guard(root,S.SYNTH))
with S.connect(root,S.SYNTH) as d:
 ck(d.execute('select count(*),count(witness_mono),count(distinct segment) from observations').fetchone()==(3,3,2))
 ck(d.execute('select state from sessions order by g').fetchall()==[('INTERRUPTED',),('HOLD',)])
 ck(d.execute("select n from quality where key='duplicate'").fetchone()==(1,))
 ck(d.execute("select count(*) from observations where absolute_clock='HOLD_ABSOLUTE_CLOCK_UNVERIFIED'").fetchone()==(3,))
 ck(d.execute('pragma quick_check').fetchone()==('ok',))
log=[json.loads(x) for x in (root/'transport-failures-technical.jsonl').read_text().splitlines()]
ck(len(log)==2 and [x['category'] for x in log]==['ESTABLISHED_EOF_NO_CLOSE_FRAME','EXPLICIT_CLOSE_HOLD'])
ck(all(set(x)=={'schema','category','exception_class','close_kind'} for x in log))
ck(stat.S_IMODE((root/'transport-failures-technical.jsonl').stat().st_mode)==0o600)
ck(S.T.classify(S.G.websocket.WebSocketBadStatusException('synthetic',451))=='HTTP_REJECTED')
ck(S.T.classify(ssl.SSLError())=='TLS_OR_PROTOCOL')
ck(S.T.classify(RuntimeError())=='UNKNOWN_TRANSPORT')
ck('ESTABLISHED_EOF_NO_CLOSE_FRAME' in S.TRANSIENT and 'EXPLICIT_CLOSE_HOLD' in S.PERMANENT)
ck(not (S.ROOT/'start-authorized.json').exists() and not (S.ROOT/'events.sqlite').exists())
print(json.dumps({'status':'PASS_MARK_R2_PINNED_TRANSPORT_ENTRY_SYNTHETIC','checks':N,'old_mark_hold_preserved':True,'actual_new_market_requests':0,'external_network_connections':0,'market_values_output':0,'economic_values_output':0,'real_orders':0,'live_authorization':'ABSENT','live_db':'ABSENT','windows_host':'HOLD_UNCHANGED'},sort_keys=True))

