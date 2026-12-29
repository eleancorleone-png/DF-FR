"""One shared adapter regression into existing Spot, USD-M kline, mark consumers.
Synthetic socketpairs only; no live files or real source requests.
"""
import os,sys,json,time,socket,importlib.util,hashlib,struct
from pathlib import Path
from websocket import ABNF
import transport_r2 as T
R=Path(__file__).resolve().parent;N=0;BASE=1700000040000
SP=Path('/home/northstarlab/df-fr-shared-arrival-journal-20261229-private/spot-service-r1/service.py')
UP=Path('/home/northstarlab/df-fr-usdm-arrival-synthetic-20261229-private/usdm-service-r1/service.py')
MP=Path('/home/northstarlab/df-fr-usdm-mark-field-service-20261229-private/service.py')
def ck(x):
 global N
 assert x;N+=1
def module(n,p,h):
 ck(hashlib.sha256(p.read_bytes()).hexdigest()==h)
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def patch(m):
 m.classify=T.classify;m.TRANSIENT=set(m.TRANSIENT)|T.TRANSIENT;m.PERMANENT=set(m.PERMANENT)|T.PERMANENT
def textframe(x):
 f=ABNF.create_frame(x,ABNF.OPCODE_TEXT);f.mask=0;return f.format()
def kline(i):
 t=BASE+i*60000
 return json.dumps({'e':'kline','s':'SOLUSDT','E':t+60000,'k':{'s':'SOLUSDT','i':'1m','x':True,'t':t,'T':t+59999,'o':'100','h':'103','l':'99','c':'101','v':'1','q':'101'}})
def mark(i):
 return json.dumps({'e':'markPriceUpdate','s':'SOLUSDT','E':BASE+i*3000,'T':BASE+600000,'st':1,'p':'100','i':'100','r':'0.001'})
def feed(root,rows,policy=False):
 a,b=socket.socketpair();ws=T.ObservedWebSocket();ws.sock=a;ws.connected=True
 for row in rows:b.sendall(textframe(row))
 if policy:
  f=ABNF.create_frame(struct.pack('!H',1008),ABNF.OPCODE_CLOSE);f.mask=0;b.sendall(f.format())
 b.close()
 return T.Feed(ws,root/'synthetic-transport-log.jsonl')
def call(m,root,db,rows,advance,policy=False):
 f=feed(root,rows,policy);cn=time.monotonic_ns();cw=time.time_ns()
 try:return m.consume_session(root,db,f,advance,cn,cw,cn+10**10)
 finally:f.close()
def mark_call(m,root,rows,policy=False):
 f=feed(root,rows,policy);cn=time.monotonic_ns();cw=time.time_ns()
 try:return m.session(root,m.SYNTH,f,cn,cw,cn+10**10)
 finally:f.close()
def main():
 os.umask(0o077)
 S=module('spot_cold_transport',SP,'489904fdd65f70dd4d56dc97e1741ae217a606d5ca67984d6ad628395d734c49');patch(S);S.J.R=R
 root=R/'synthetic-spot';root.mkdir(mode=0o700);db=root/'data.sqlite';S.J.init(db,'SYNTHETIC_CONTROL',100)
 ck(call(S,root,db,[kline(i) for i in range(8)],S.C.advance)=='ESTABLISHED_EOF_NO_CLOSE_FRAME')
 ck(S.guarded(root,db,'SYNTHETIC_CONTROL'));ck(S.J.status(db)['closed_unique_records']==8)
 ck(call(S,root,db,[kline(7),kline(8)],S.C.advance,True)=='EXPLICIT_CLOSE_HOLD')
 ck(S.persist_permanent(root,'EXPLICIT_CLOSE_HOLD')==78 and not S.guarded(root,db,'SYNTHETIC_CONTROL'))
 with S.J.opened(db,'ro') as q:
  ck(q.execute('SELECT count(*),count(witness_mono) FROM observations').fetchone()==(9,9))
  a,b=[S.J.dec(x[0]) for x in q.execute('SELECT consumer_state FROM segments ORDER BY segment')]
  ck(a['reference_intervals']==1 and b['reference_intervals']==0)
 U=module('usdm_cold_transport',UP,'e71aea697d4e575a37273b9abf8add0389e4c28e720659a56dbf0bb5efcd4f47');patch(U);U.J.R=R
 root=R/'synthetic-usdm';root.mkdir(mode=0o700);db=root/'data.sqlite';U.J.init(db,'SYNTHETIC_CONTROL',100)
 ck(call(U,root,db,[kline(0),kline(1),kline(2)],U.technical_consumer)=='ESTABLISHED_EOF_NO_CLOSE_FRAME')
 ck(U.guarded(root,db,'SYNTHETIC_CONTROL'))
 ck(call(U,root,db,[kline(2),kline(3)],U.technical_consumer,True)=='EXPLICIT_CLOSE_HOLD')
 ck(U.persist_permanent(root,'EXPLICIT_CLOSE_HOLD')==78 and not U.guarded(root,db,'SYNTHETIC_CONTROL'))
 with U.J.opened(db,'ro') as q:ck(q.execute('SELECT count(*),count(witness_mono) FROM observations').fetchone()==(3,3))
 M=module('mark_cold_transport',MP,'b9bbcd6e86dac723b401605a4c0e5875dfc88e21ae77f262f408f12d9b855487');patch(M.G);M.ROOT=R
 root=R/'synthetic-mark';root.mkdir(mode=0o700)
 with M.connect(root,M.SYNTH,create=True):pass
 ck(mark_call(M,root,[mark(0),mark(1)])=='ESTABLISHED_EOF_NO_CLOSE_FRAME');ck(M.guard(root,M.SYNTH))
 ck(mark_call(M,root,[mark(1),mark(2)],True)=='EXPLICIT_CLOSE_HOLD')
 ck(M.G.persist_permanent(root,'EXPLICIT_CLOSE_HOLD')==78 and not M.guard(root,M.SYNTH))
 with M.connect(root,M.SYNTH) as q:ck(q.execute('SELECT count(*),count(witness_mono),count(distinct segment) FROM observations').fetchone()==(3,3,2))
 for d in (R/'synthetic-spot',R/'synthetic-usdm',R/'synthetic-mark'):
  a=[json.loads(x) for x in (d/'synthetic-transport-log.jsonl').read_text().splitlines()]
  ck(len(a)==2 and a[0]['category']=='ESTABLISHED_EOF_NO_CLOSE_FRAME' and a[1]['category']=='EXPLICIT_CLOSE_HOLD')
 out={'status':'PASS_SHARED_TRANSPORT_R2_THREE_SOURCE_SYNTHETIC_INTEGRATION','checks':N,'sources':['SPOT_REFERENCE','USDM_KLINE_SOURCE_ONLY','USDM_MARK_SOURCE_ONLY'],'market_requests':0,'external_network_connections':0,'economic_values_output':0,'raw_market_values_output':0,'exception_strings_output':0,'old_markers_changed':False}
 with (R/'integration-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()
