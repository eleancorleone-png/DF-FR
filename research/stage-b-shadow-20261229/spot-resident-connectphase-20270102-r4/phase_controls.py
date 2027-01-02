import errno,socket,ssl
import stage_driver as C
from controls import T,run_case
H=T.websocket._http
class MockSocket:
 def __init__(self,*a):pass
 def settimeout(self,*a):pass
 def setsockopt(self,*a):pass
 def connect(self,*a):raise raised
 def close(self):pass
def actual_pinned_tcp(err):
 global raised
 raised=err;original=H.socket.socket
 try:
  H.socket.socket=MockSocket
  try:H._open_socket([(socket.AF_INET,socket.SOCK_STREAM,0,'',('203.0.113.1',443))],[],1)
  except OSError as e:return e
  raise AssertionError('expected')
 finally:H.socket.socket=original
checks=0
for err,category in ((TimeoutError(),'TCP_CONNECT_TIMEOUT'),(ConnectionRefusedError(errno.ECONNREFUSED,'synthetic'),'TCP_CONNECT_REFUSED'),(OSError(errno.ENETUNREACH,'synthetic'),'TCP_CONNECT_UNREACHABLE'),(OSError(errno.EHOSTUNREACH,'synthetic'),'TCP_CONNECT_UNREACHABLE'),(ConnectionResetError(errno.ECONNRESET,'synthetic'),'TCP_CONNECT_RESET')):
 e=actual_pinned_tcp(err);assert C.verified_tcp_failure(T,e)==category
 assert C.handshake(T,e)['stage']=='CONNECT_TCP' and C.handshake(T,e)['category']==category;checks+=1
 out,delays,cl=run_case([], 'FAILURE_STREAK_EXHAUSTED',handshake=e)
 assert len(out)==3 and delays==[30,60] and not cl and all(not x['verified_101'] for x in out);checks+=1
# Attribute spoof, timeout without trace and disallowed errno fail closed.
e=TimeoutError();e.remote_ip='synthetic';assert C.handshake(T,e)['category']=='UNKNOWN_TRANSPORT';checks+=1
assert C.handshake(T,TimeoutError())['category']=='UNKNOWN_TRANSPORT';checks+=1
assert C.handshake(T,actual_pinned_tcp(OSError(errno.EACCES,'synthetic')))['category']=='UNKNOWN_TRANSPORT';checks+=1
assert C.handshake(T,ssl.SSLCertVerificationError())['category']=='TLS_OR_PROTOCOL';checks+=1
assert C.handshake(T,T.websocket.WebSocketBadStatusException('synthetic',403))['category']=='HTTP_REJECTED';checks+=1
print("PASS pinned TCP structured trace + bounded no-101 retry; unproved/cert/HTTP/permission held",checks)
