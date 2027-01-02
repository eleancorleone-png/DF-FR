"""Actual local socketpair TLS/HTTP phase proofs; no external socket."""
import socket,ssl,threading,time,tempfile,subprocess
from pathlib import Path
from controls import T,run_case
import stage_driver as C
H=T.websocket._http;K=T.websocket._handshake
assert C.phase_pins(T)
# Strict actual TLS negotiation with silent peer: exact stdlib handshake
# line and pinned websocket-client wrapping traceback.
a,b=socket.socketpair();a.settimeout(.05)
try:
 try:H._ssl_socket(a,{'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True},'localhost')
 except TimeoutError as e:
  result=C.handshake(T,e);assert result['category']=='TLS_HANDSHAKE_TIMEOUT',result
  z,delays,cl=run_case([], 'FAILURE_STREAK_EXHAUSTED',handshake=e)
  assert len(z)==3 and delays==[30,60] and not cl
 else:raise AssertionError('expected timeout')
finally:a.close();b.close()
# Local trusted fixture CA/cert, no external networking and no production certs.
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp);cert=root/'cert.pem';key=root/'key.pem'
 r=subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost','-keyout',str(key),'-out',str(cert)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 assert r.returncode==0
 srvctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);srvctx.load_cert_chain(cert,key)
 cli=ssl.create_default_context(cafile=str(cert))
 def case(reply,expected):
  a,b=socket.socketpair();a.settimeout(.1);b.settimeout(1)
  def server():
   try:
    with srvctx.wrap_socket(b,server_side=True) as s:
     req=b''
     while b'\r\n\r\n' not in req:req+=s.recv(4096)
     if reply:s.sendall(reply)
     time.sleep(.2)
   except OSError:pass
  th=threading.Thread(target=server);th.start()
  try:
   ws=H._ssl_socket(a,{'context':cli,'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True},'localhost')
   try:
    try:K.handshake(ws,'wss://localhost/fixture','localhost',443,'/fixture')
    except Exception as e:
     z=C.handshake(T,e);assert z['category']==expected,z
    else:raise AssertionError('expected header timeout')
   finally:ws.close()
  finally:a.close();b.close();th.join()
 case(b'','HTTP_UPGRADE_READ_TIMEOUT')
 case(b'HTTP/1.1 101 Switching Protocols\r\n','HTTP_UPGRADE_READ_TIMEOUT')
 case(b'HTTP/1.1 403 Forbidden\r\n','UNKNOWN_TRANSPORT')
 case(b'HTTP/1.1 403 Forbidden\r\nContent-Length: 10\r\n\r\n','UNKNOWN_TRANSPORT')
assert C.handshake(T,TimeoutError())['category']=='UNKNOWN_TRANSPORT'
assert C.handshake(T,ssl.SSLCertVerificationError())['category']=='TLS_OR_PROTOCOL'
assert C.handshake(T,T.websocket.WebSocketBadStatusException('fixture',429))['category']=='HTTP_REJECTED'
print('PASS strict local TLS handshake + HTTP response-phase timeout checks; known rejection holds; actual external connections=0')
