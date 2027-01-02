import socket,ssl,importlib.util,threading
from pathlib import Path
import stage_driver as C
p=Path.home()/'df-fr-shared-transport-r2-20261229-private/transport_r2.py'
spec=importlib.util.spec_from_file_location('T',p);T=importlib.util.module_from_spec(spec);spec.loader.exec_module(T)
assert C.phase_pins(T)
def assert_hold(z,stage):
 assert z['stage']==stage and z['category']=='TLS_OR_PROTOCOL'
 assert C.finalize([z],1,False)['would_exit']==78
a,b=socket.socketpair()
a.settimeout(.5)
def peer():
 try:b.recv(4096)
 finally:b.close()
t=threading.Thread(target=peer);t.start()
try:
 try:T.websocket._http._ssl_socket(a,{'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True},'localhost')
 except ssl.SSLEOFError as e:
  assert_hold(C.handshake(T,e),'CONNECT_TLS_HANDSHAKE')
  assert_hold(C.handshake(T,e,stage='HTTP_UPGRADE'),'CONNECT_TLS_OR_PROTOCOL')
 else:raise AssertionError('expected handshake EOF')
finally:a.close();t.join()
assert_hold(C.handshake(T,ssl.SSLEOFError(ssl.SSL_ERROR_EOF,'synthetic')),'CONNECT_TLS_OR_PROTOCOL')
assert_hold(C.handshake(T,ssl.SSLCertVerificationError()),'CONNECT_TLS_OR_PROTOCOL')
assert_hold(C.handshake(T,ssl.SSLError()),'CONNECT_TLS_OR_PROTOCOL')
assert C.handshake(T,TimeoutError())['category']=='UNKNOWN_TRANSPORT'
assert C.handshake(T,T.websocket.WebSocketBadStatusException('fixture',429))['category']=='HTTP_REJECTED'
print('PASS local EOF phase diagnostic; all TLS errors remain HOLD; no external connection; 7 checks')
