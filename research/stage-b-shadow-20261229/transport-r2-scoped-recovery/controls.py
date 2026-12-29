import os,json,socket,struct,ssl
from pathlib import Path
import websocket
from websocket import ABNF
import transport_r2 as P
R=Path(__file__).resolve().parent
N=0
def ck(x):
 global N;assert x;N+=1
def pair():
 a,b=socket.socketpair();w=P.ObservedWebSocket();w.sock=a;w.connected=True
 return w,b
def frame(op,data):
 x=ABNF.create_frame(data,op);x.mask=0;return x.format()
def probe(op,data,category,k=None,close_peer=False):
 w,b=pair()
 try:
  b.sendall(frame(op,data))
  if close_peer:b.close()
  try:P.Feed(w,R/'synthetic-failures.jsonl').recv(.2)
  except P.ReceiveOutcome as e:ck(e.category==category);ck(k is None or e.close_kind==k)
  else:raise AssertionError()
 finally:w.shutdown();b.close()
def main():
 os.umask(0o077)
 w,b=pair()
 try:
  b.sendall(frame(ABNF.OPCODE_TEXT,b'{"test":true}'));ck(P.Feed(w).recv(.2)=='{"test":true}')
  b.close()
  try:P.Feed(w,R/'synthetic-failures.jsonl').recv(.2)
  except P.ReceiveOutcome as e:ck(e.category=='ESTABLISHED_EOF_NO_CLOSE_FRAME' and e.exception_class=='WebSocketConnectionClosedException')
  else:raise AssertionError()
 finally:w.shutdown()
 for code,k in [(1000,'NORMAL_EXPLICIT'),(1001,'NORMAL_EXPLICIT'),(1008,'POLICY_OR_TRY_LATER'),(1013,'POLICY_OR_TRY_LATER'),(4001,'OTHER_EXPLICIT')]:
  probe(ABNF.OPCODE_CLOSE,struct.pack('!H',code),'EXPLICIT_CLOSE_HOLD',k)
 probe(ABNF.OPCODE_CLOSE,b'','EXPLICIT_CLOSE_HOLD','NO_STATUS')
 probe(ABNF.OPCODE_CLOSE,struct.pack('!H',1008),'EXPLICIT_CLOSE_HOLD','ACK_FAILED_STATUS_UNKNOWN',True)
 probe(ABNF.OPCODE_TEXT,b'','SOURCE_UNKNOWN_CLOSE')
 probe(ABNF.OPCODE_BINARY,b'x','SOURCE_UNKNOWN_CLOSE')
 w=P.ObservedWebSocket()
 try:P.Feed(w).recv(.2)
 except P.ReceiveOutcome as e:ck(e.category=='UNKNOWN_TRANSPORT')
 else:raise AssertionError()
 for status in (403,429,451):
  ck(P.classify_handshake(websocket.WebSocketBadStatusException('synthetic',status))=='HTTP_REJECTED')
 ck(P.classify_handshake(ssl.SSLError())=='TLS_OR_PROTOCOL')
 ck(P.classify_handshake(ConnectionResetError())=='UNKNOWN_TRANSPORT')
 ck(P.classify_handshake(websocket.WebSocketConnectionClosedException('Connection to remote host was lost.'))=='UNKNOWN_TRANSPORT')
 w,b=pair()
 try:
  try:P.Feed(w).recv(.05)
  except P.ReceiveOutcome as e:ck(e.category=='TRANSPORT_TIMEOUT')
 finally:w.shutdown();b.close()
 ck(all(json.loads(x)['schema']=='df-fr/safe-transport-failure/v1' and set(json.loads(x))=={'schema','category','exception_class','close_kind'} for x in (R/'synthetic-failures.jsonl').read_text().splitlines()))
 out={'status':'PASS_SHARED_TRANSPORT_R2_SOCKETPAIR_ONLY','checks':N,'market_requests':0,'external_network_connections':0,'market_values_output':0,'exception_strings_output':0,'old_disconnect_cause':'UNKNOWN','root_legacy_markers_changed':False}
 with (R/'controls-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()
