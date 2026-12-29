"""Shared conservative WebSocket receive adapter, pinned 1.9.2 library.
No source chooses a route here; no market values or exception strings in receipts.
"""
import os,json,stat,ssl,hashlib,importlib.util,struct
from pathlib import Path
import websocket
from websocket import ABNF
P=Path('/home/northstarlab/df-fr-transport-eof-synthetic-20261229-private/transport.py')
PIN='988817b8530f2aa62af69f1fe350205df25c7eeafd721fd3e0883ca279e60d3b'
assert hashlib.sha256(P.read_bytes()).hexdigest()==PIN and websocket.__version__=='1.9.2'
s=importlib.util.spec_from_file_location('pinned_observed_websocket',P);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
ObservedWebSocket=m.ObservedWebSocket
TRANSIENT={'TRANSPORT_TIMEOUT','TRANSPORT_RESET','ESTABLISHED_EOF_NO_CLOSE_FRAME'}
PERMANENT={'EXPLICIT_CLOSE_HOLD','HTTP_REJECTED','TLS_OR_PROTOCOL','UNKNOWN_TRANSPORT','SOURCE_UNKNOWN_CLOSE','DURABILITY_UNKNOWN'}
EX_CLASSES={'WebSocketBadStatusException','WebSocketConnectionClosedException','WebSocketTimeoutException','WebSocketProtocolException','WebSocketPayloadException','TimeoutError','ConnectionResetError','BrokenPipeError','SSLError','SSLEOFError','SSLCertVerificationError','UnicodeDecodeError','NONE','OTHER'}
CLOSE_KINDS={'POLICY_OR_TRY_LATER','NORMAL_EXPLICIT','NO_STATUS','OTHER_EXPLICIT','ACK_FAILED_STATUS_UNKNOWN','NONE'}
def cls(e):
 n=type(e).__name__ if e is not None else 'NONE'
 return n if n in EX_CLASSES else 'OTHER'
class ReceiveOutcome(Exception):
 def __init__(self,category,exception_class='NONE',close_kind='NONE'):
  self.category=category if category in TRANSIENT|PERMANENT else 'UNKNOWN_TRANSPORT'
  self.exception_class=exception_class if exception_class in EX_CLASSES else 'OTHER'
  self.close_kind=close_kind if close_kind in CLOSE_KINDS else 'NONE'
  super().__init__(self.category)
def close_kind(data):
 if not data:return 'NO_STATUS'
 if type(data) is not bytes or len(data)<2:return 'OTHER_EXPLICIT'
 code=struct.unpack('!H',data[:2])[0]
 if code in (1008,1013):return 'POLICY_OR_TRY_LATER'
 if code in (1000,1001):return 'NORMAL_EXPLICIT'
 return 'OTHER_EXPLICIT'
def classify_handshake(e):
 if isinstance(e,websocket.WebSocketBadStatusException):return 'HTTP_REJECTED'
 if isinstance(e,(ssl.SSLError,websocket.WebSocketProtocolException,websocket.WebSocketPayloadException)):return 'TLS_OR_PROTOCOL'
 return 'UNKNOWN_TRANSPORT'
def classify(e):
 return e.category if isinstance(e,ReceiveOutcome) else classify_handshake(e)
def record_failure(path,category,exception_class,close_status='NONE'):
 p=Path(path);r=p.parent
 if not r.is_dir() or r.is_symlink() or stat.S_IMODE(r.stat().st_mode)!=0o700:raise ValueError('PRIVATE_LOG')
 if category not in TRANSIENT|PERMANENT or exception_class not in EX_CLASSES or close_status not in CLOSE_KINDS:raise ValueError('LOG_ENUM')
 fd=os.open(p,os.O_WRONLY|os.O_APPEND|os.O_CREAT|os.O_NOFOLLOW,0o600)
 try:
  if not stat.S_ISREG(os.fstat(fd).st_mode) or stat.S_IMODE(os.fstat(fd).st_mode)!=0o600:raise ValueError('PRIVATE_LOG')
  b=(json.dumps({'schema':'df-fr/safe-transport-failure/v1','category':category,'exception_class':exception_class,'close_kind':close_status},sort_keys=True)+'\n').encode('ascii')
  if os.write(fd,b)!=len(b):raise ValueError('PRIVATE_LOG')
  os.fsync(fd)
 finally:os.close(fd)
 fd=os.open(r,os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
class Feed:
 def __init__(self,ws,log=None):
  if not isinstance(ws,ObservedWebSocket):raise ValueError('OBSERVED_SOCKET_REQUIRED')
  self.ws=ws;self.log=log
 def fail(self,c,e=None,k='NONE'):
  ex=cls(e)
  if self.log is not None:
   try:record_failure(self.log,c,ex,k)
   except Exception:raise ReceiveOutcome('DURABILITY_UNKNOWN') from None
  raise ReceiveOutcome(c,ex,k) from None
 def recv(self,remaining):
  w=self.ws
  # Verified 101 is caller responsibility; local already-closed never transient.
  established=w.connected and w.sock is not None and not w.close_frame_observed
  if not established:self.fail('EXPLICIT_CLOSE_HOLD' if w.close_frame_observed else 'UNKNOWN_TRANSPORT')
  try:
   w.settimeout(remaining)
   with w.readlock:opcode,frame=w.recv_data_frame(control_frame=False)
  except Exception as e:
   c=m.classify_receive(w,exc=e,established=bool(established))
   self.fail(c,e,'ACK_FAILED_STATUS_UNKNOWN' if w.close_frame_observed else 'NONE')
  if opcode==ABNF.OPCODE_CLOSE:self.fail('EXPLICIT_CLOSE_HOLD',k=close_kind(frame.data))
  if opcode!=ABNF.OPCODE_TEXT:self.fail('SOURCE_UNKNOWN_CLOSE')
  try:
   data=frame.data.decode('utf-8') if type(frame.data) is bytes else frame.data
   if type(data) is not str or not data:raise ValueError()
  except Exception as e:self.fail('SOURCE_UNKNOWN_CLOSE',e)
  return data
 def close(self):self.ws.shutdown()
def connect(source,**kwargs):
 # The source-specific caller supplies its pinned allowed URL. No redirect,
 # proxy, account or retry is introduced here.
 if kwargs.get('redirect_limit')!=0 or kwargs.get('sslopt',{}).get('cert_reqs')!=ssl.CERT_REQUIRED or kwargs.get('sslopt',{}).get('check_hostname') is not True:raise ValueError('TLS_POLICY')
 return websocket.create_connection(source,class_=ObservedWebSocket,**kwargs)
