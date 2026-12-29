"""Synthetic-only service policy and durable permanent restart guard."""
import os,sys,json,time,ssl
from pathlib import Path
import service as S
import journal as J
import consumer_decimal as C
import websocket
R=Path(__file__).resolve().parent
N=0
def check(x):
 global N
 if not x:raise AssertionError('CONTROL')
 N+=1
def wire(i,changed=False):
 t=1700000040000+i*60000;c=101+int(changed)
 return json.dumps({'e':'kline','s':'SOLUSDT','E':t+60000,'k':{'s':'SOLUSDT','i':'1m','x':True,'t':t,'T':t+59999,'o':'100','c':str(c),'h':str(c+1),'l':'99','v':'1','q':'100'}})
class Feed:
 def __init__(self,frames):self.it=iter(frames);self.calls=0
 def recv(self,remaining):
  self.calls+=1;x=next(self.it)
  if isinstance(x,Exception):raise x
  return x
def session(root,db,frames):
 cn=time.monotonic_ns()
 return S.consume_session(root,db,Feed(frames),C.advance,cn,time.time_ns(),cn+30*1000000000)
def main():
 os.umask(0o077)
 root=R/'synthetic-runtime';root.mkdir(mode=0o700);p=root/'control.sqlite'
 check(S.guarded(root,p,'SYNTHETIC_CONTROL'));J.init(p,'SYNTHETIC_CONTROL',100000)
 check(session(root,p,[wire(i) for i in range(8)]+[TimeoutError()])=='TRANSPORT_TIMEOUT')
 q=J.status(p);check(q['closed_unique_records']==q['persisted_commit_witnesses']==8 and q['sessions']==1)
 check(S.guarded(root,p,'SYNTHETIC_CONTROL'))
 check(session(root,p,[wire(7),wire(8),wire(10),json.dumps({'e':'serverShutdown','E':10,'T':11})])=='SOURCE_SHUTDOWN')
 q=J.status(p);check(q['closed_unique_records']==q['persisted_commit_witnesses']==10 and q['sessions']==2 and q['segments']==3 and q['gap_segments']==1 and q['quality_counts']['duplicate']==1)
 with J.opened(p,'ro') as db:
  a=[J.dec(x[0]) for x in db.execute('SELECT consumer_state FROM segments ORDER BY segment')]
  check([x['reference_intervals'] for x in a]==[1,0,0])
 check(session(root,p,[wire(7,True)])=='JOURNAL_HOLD')
 check(not S.guarded(root,p,'SYNTHETIC_CONTROL'))
 check(S.persist_permanent(root,'JOURNAL_HOLD')==78)
 check(not S.guarded(root,p,'SYNTHETIC_CONTROL'))
 # Durable marker alone prevents attempts even before a database exists.
 b=R/'synthetic-http';b.mkdir(mode=0o700)
 check(S.persist_permanent(b,'HTTP_REJECTED')==78 and not S.guarded(b,b/'never.sqlite','SYNTHETIC_CONTROL'))
 check(S.classify(websocket.WebSocketBadStatusException('synthetic',403))=='HTTP_REJECTED')
 check(S.classify(websocket.WebSocketBadStatusException('synthetic',451))=='HTTP_REJECTED')
 check(S.classify(websocket.WebSocketBadStatusException('synthetic',429))=='HTTP_REJECTED')
 for e,c in [(ssl.SSLError(),'TLS_OR_PROTOCOL'),(ConnectionResetError(),'TRANSPORT_RESET'),(websocket.WebSocketTimeoutException(),'TRANSPORT_TIMEOUT'),(websocket.WebSocketConnectionClosedException(),'UNKNOWN_TRANSPORT'),(ValueError(),'UNKNOWN_TRANSPORT')]:check(S.classify(e)==c)
 check(S.shutdown_message('{"e":"serverShutdown","E":10,"T":11}'))
 check(not S.shutdown_message('{"e":"serverShutdown","E":10,"T":0}') and not S.shutdown_message('{"e":"serverShutdown","E":10,"E":12,"T":13}'))
 fd=S.lock(root)
 try:
  try:S.lock(root)
  except BlockingIOError:check(True)
  else:raise AssertionError('LOCK')
 finally:os.close(fd)
 check(not (R/'cutover-authorized.json').exists() and not (R/'live.sqlite').exists())
 result={'status':'PASS_SYNTHETIC_SERVICE_GUARDS_ONLY','checks':N,'scope':'BINANCE_SPOT_SOLUSDT_1M_ONLY','actual_market_connections':0,'raw_market_values_output':0,'economic_values_output':0,'derived_economic_hashes_output':0,'real_orders':0,'virtual_fills':0,'absolute_cross_clock_qualification':'HOLD','formal_qualification':'NOT_EVALUATED','live_cutover_authorized':False,'service_installed':False}
 S.marker(R,'controls-technical.json',result);print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
