import os,sys,socket,struct,json,ssl,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
import transport_r2 as P
from websocket import ABNF
R=Path(__file__).parent;n=0
def ck(x):
 global n
 assert x
 n+=1
def probe(op,payload,expected,close_peer=False):
 a,b=socket.socketpair();w=P.ObservedWebSocket();w.sock=a;w.connected=True
 try:
  if op is not None:
   f=ABNF.create_frame(payload,op);f.mask=0;b.sendall(f.format())
  if close_peer:b.close()
  try:P.Feed(w).recv(.1)
  except P.ReceiveOutcome as e:ck(e.category==expected);ck(str(e)==expected)
  else:ck(False)
 finally:w.shutdown();b.close()
ck(hashlib.sha256((R/'transport_r2.py').read_bytes()).hexdigest()=='d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3')
probe(None,b'','ESTABLISHED_EOF_NO_CLOSE_FRAME',True)
probe(ABNF.OPCODE_CLOSE,struct.pack('!H',1008)+b'private fixture text','EXPLICIT_CLOSE_HOLD',True)
probe(ABNF.OPCODE_CLOSE,struct.pack('!H',1001),'EXPLICIT_CLOSE_HOLD')
ck(P.classify_handshake(ConnectionResetError())=='UNKNOWN_TRANSPORT')
ck(P.classify_handshake(ssl.SSLCertVerificationError())=='TLS_OR_PROTOCOL')
ck(P.classify_handshake(P.websocket.WebSocketBadStatusException('private fixture text',451))=='HTTP_REJECTED')
for f in ('controls-technical.json','integration-technical.json'):
 d=json.loads((R/f).read_bytes());ck(d['external_network_connections']==d['market_requests']==d['exception_strings_output']==0)
out=dict(status='PASS_INDEPENDENT_SHARED_TRANSPORT_SYNTHETIC_ONLY',checks=n,external_network_connections=0,market_requests=0,exception_strings_output=0,legacy_disconnect_cause='UNKNOWN')
(R/'independent-transport-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))
