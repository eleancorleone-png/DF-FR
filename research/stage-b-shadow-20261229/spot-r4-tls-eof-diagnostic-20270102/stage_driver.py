"""Stage-resolved single-attempt source driver candidate, synthetic evidence only.
Reuses pinned service r1/r2 journal and transport contracts; no live launcher or authorization.
No request/route expansion, no retry, original permanent-HOLD untouched.
"""
import os,sys,ssl,json,stat,hashlib,sqlite3,errno
from pathlib import Path
H=Path.home();B=H/'df-fr-shared-arrival-journal-20261229-private'
PINS={B/'spot-service-r2/service.py':'383327c789985ba56f7a1da5c858e4fadbb0e857c77ae156b460f50cfbd0b9eb',B/'spot-service-r1/service.py':'489904fdd65f70dd4d56dc97e1741ae217a606d5ca67984d6ad628395d734c49',B/'journal.py':'0480500ca1190c976b0e72642b1afaf8bca41170059ba1e9d91793211d2465bc',H/'df-fr-shared-transport-r2-20261229-private/transport_r2.py':'d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3',H/'df-fr-shared-arrival-decimal-r1-20261229-private/consumer_decimal.py':'88b22f172202031356043350cfe54424fc926652b84435523a25773744dab37a'}
TCP_TRANSIENT={'TCP_CONNECT_TIMEOUT','TCP_CONNECT_REFUSED','TCP_CONNECT_UNREACHABLE','TCP_CONNECT_RESET'}
HTTP_PIN='79e8ab98e09d3c1357f28d6845131ee1cb344ab5701c9925e8d2032d3fa6b2a6'
HANDSHAKE_PIN='ce39525fe9fc3fbc1dd378a23190edb63953285dd6fb408ed70a8770e31c5cbe'
SOCKET_PIN='0e1bf0eba2a9c26eae1ef35c3b71dd4511d0921a97047c15746405f7e150aa6a'
CORE_PIN='3011b43e249623594045c808e7fb847aea938a910993eeea85fe7e6ac83f45de'
SSL_PIN='a1018532622fe828b2de7aa81c100375e383c7e4f500bc198ba25e8284c8002b'
PHASE_TRANSIENT=TCP_TRANSIENT|{'TLS_HANDSHAKE_TIMEOUT','HTTP_UPGRADE_READ_TIMEOUT'}
TRANSIENT=PHASE_TRANSIENT|{'TRANSPORT_TIMEOUT','TRANSPORT_RESET','ESTABLISHED_EOF_NO_CLOSE_FRAME','SOURCE_SHUTDOWN','NORMAL_CONNECTION_ROTATION'}
PERMANENT={'HTTP_REJECTED','TLS_OR_PROTOCOL','UNKNOWN_TRANSPORT','SOURCE_CONTRACT','JOURNAL_HOLD','CAPACITY_HOLD','DURABILITY_UNKNOWN','LOCAL_PREPARATION','SOURCE_UNKNOWN_CLOSE','EXPLICIT_CLOSE_HOLD'}
STAGES={'CONNECT_TLS_HANDSHAKE','HTTP_UPGRADE_READ','CONNECT_TCP','LOCAL_PREPARATION','CONNECT_ESTABLISHMENT','CONNECT_TLS_OR_PROTOCOL','HTTP_UPGRADE','LOCAL_WRITER_OPEN','ESTABLISHED_RECEIVE','LOCAL_CLOCK','LOCAL_PERSISTENCE','LOCAL_WRITER_CLOSE','TRANSPORT_CLOSE','NORMAL_ROTATION'}
CLASSES={'ConnectionRefusedError','OSError','TimeoutError','WebSocketTimeoutException','WebSocketConnectionClosedException','WebSocketBadStatusException','WebSocketProtocolException','WebSocketPayloadException','ConnectionResetError','BrokenPipeError','SSLError','SSLEOFError','SSLCertVerificationError','UnicodeDecodeError','NONE','OTHER','SQLiteBusy','SQLiteLocked','SQLiteReadonly','SQLiteIOError','SQLiteFull','SQLiteCorrupt','SQLiteCantOpen','SQLiteNotADB','SQLitePermission','SQLiteOther'}

def verify_pins():
 return all(p.is_file() and p.resolve()==p and hashlib.sha256(p.read_bytes()).hexdigest()==digest for p,digest in PINS.items())
def entry(stage,category,eclass='NONE'):
 if stage not in STAGES or category not in TRANSIENT|PERMANENT or eclass not in CLASSES:raise ValueError('SAFE_ENUM')
 return {'stage':stage,'category':category,'exception_class':eclass}
def safe_class(T,e):
 if isinstance(e,sqlite3.Error):
  code=getattr(e,'sqlite_errorcode',None)
  return {sqlite3.SQLITE_BUSY:'SQLiteBusy',sqlite3.SQLITE_LOCKED:'SQLiteLocked',sqlite3.SQLITE_READONLY:'SQLiteReadonly',sqlite3.SQLITE_IOERR:'SQLiteIOError',sqlite3.SQLITE_FULL:'SQLiteFull',sqlite3.SQLITE_CORRUPT:'SQLiteCorrupt',sqlite3.SQLITE_CANTOPEN:'SQLiteCantOpen',sqlite3.SQLITE_NOTADB:'SQLiteNotADB',sqlite3.SQLITE_PERM:'SQLitePermission'}.get(code & 255 if type(code) is int else None,'SQLiteOther')
 c=type(e).__name__ if type(e) in (ConnectionRefusedError,OSError) else T.cls(e);return c if c in CLASSES else 'OTHER'
def verified_tcp_failure(T,e):
 # Exact pinned mature client's _open_socket tags errors only after actual
 # socket.connect(address) raised. Do not inspect or return remote_ip value.
 # Merely an errno, TimeoutError class or remote_ip attribute is insufficient.
 try:
  h=T.websocket._http
  p=Path(h.__file__)
  if T.websocket.__version__!='1.9.2' or p.resolve()!=p or hashlib.sha256(p.read_bytes()).hexdigest()!=HTTP_PIN:return None
  if not isinstance(e,OSError) or 'remote_ip' not in vars(e):return None
  tb=e.__traceback__;seen=False
  while tb is not None:
   if tb.tb_frame.f_code is h._open_socket.__code__:seen=True
   tb=tb.tb_next
  if not seen:return None
  if type(e) is TimeoutError and e.errno in (None,errno.ETIMEDOUT):return 'TCP_CONNECT_TIMEOUT'
  return {errno.ETIMEDOUT:'TCP_CONNECT_TIMEOUT',errno.ECONNREFUSED:'TCP_CONNECT_REFUSED',errno.ENETUNREACH:'TCP_CONNECT_UNREACHABLE',errno.EHOSTUNREACH:'TCP_CONNECT_UNREACHABLE',errno.ECONNRESET:'TCP_CONNECT_RESET'}.get(e.errno)
 except (AttributeError,OSError,TypeError):return None
def phase_pins(T):
 try:
  if T.websocket.__version__!='1.9.2':return False
  for module,pin in ((T.websocket._http,HTTP_PIN),(T.websocket._handshake,HANDSHAKE_PIN),(T.websocket._socket,SOCKET_PIN),(T.websocket._core,CORE_PIN),(ssl,SSL_PIN)):
   p=Path(module.__file__)
   if p.resolve()!=p or hashlib.sha256(p.read_bytes()).hexdigest()!=pin:return False
  return True
 except (AttributeError,OSError,TypeError):return False
def _frames(e):
 tb=e.__traceback__
 while tb is not None:
  yield tb.tb_frame,tb.tb_lineno
  tb=tb.tb_next
def _ordinary_chain(T,e):
 # Never inspect exception message, URL, header, socket address or SSL cert.
 # Rewrapped explicit TLS/protocol/HTTP failures remain hard holds.
 seen=set()
 for _ in range(8):
  if e is None:return True
  if id(e) in seen:return False
  seen.add(id(e))
  if isinstance(e,(ssl.SSLError,T.websocket.WebSocketBadStatusException,T.websocket.WebSocketProtocolException,T.websocket.WebSocketPayloadException)):return False
  e=e.__cause__ if e.__cause__ is not None else e.__context__
 return False
def _strict_socket(sock,established):
 # Only strict verification booleans and established/not-established bit.
 # Do not inspect certificate, cipher, endpoint, headers or raw socket data.
 return type(sock)is ssl.SSLSocket and sock.context.check_hostname is True and sock.context.verify_mode==ssl.CERT_REQUIRED and (sock.version() is not None)==established
def verified_preupgrade_timeout(T,e):
 if not phase_pins(T) or not _ordinary_chain(T,e):return None
 h=T.websocket._http;k=T.websocket._handshake;ss=T.websocket._socket
 frames=list(_frames(e));codes={f.f_code for f,_ in frames}
 try:
  # The exact pinned ssl.py line 1333 invokes _sslobj.do_handshake, not
  # local TLS context/cert setup, gettimeout, or finally settimeout.
  if type(e)is TimeoutError and e.errno in (None,errno.ETIMEDOUT) and h._ssl_socket.__code__ in codes and h._wrap_sni_socket.__code__ in codes:
   for f,line in frames:
    if f.f_code is ssl.SSLSocket.do_handshake.__code__ and line==1333 and _strict_socket(f.f_locals.get('self'),False):
     return ('CONNECT_TLS_HANDSHAKE','TLS_HANDSHAKE_TIMEOUT')
  # Exact initial HTTP response header read only, not rejected-response
  # body drain or outbound handshake send. Check only parsed numeric
  # status slot, not any status line, headers or body. Any complete non101
  # status is a hard hold. TLS socket must already be strictly verified.
  if type(e) in (TimeoutError,T.websocket.WebSocketTimeoutException):
   if not (any(f.f_code is k.handshake.__code__ and line==73 for f,line in frames) and any(f.f_code is k._get_resp_headers.__code__ and line==152 for f,line in frames) and ss.recv_line.__code__ in codes and ss.recv.__code__ in codes):return None
   for f,line in frames:
    if f.f_code is h.read_headers.__code__ and line==408:
     status=f.f_locals.get('status','UNKNOWN')
     if (status is None or type(status)is int and status==101) and _strict_socket(f.f_locals.get('sock'),True):
      return ('HTTP_UPGRADE_READ','HTTP_UPGRADE_READ_TIMEOUT')
 except (AttributeError,TypeError,OSError,ValueError):return None
 return None
def verified_tls_handshake_eof(T,e):
 # Only a diagnostic phase label. Never downgrade the permanent TLS gate.
 if type(e) is not ssl.SSLEOFError or e.errno!=ssl.SSL_ERROR_EOF or not phase_pins(T):return False
 if e.__cause__ is not None or e.__context__ is not None:return False
 try:
  h=T.websocket._http;frames=list(_frames(e));codes={f.f_code for f,_ in frames}
  if not (h._ssl_socket.__code__ in codes and h._wrap_sni_socket.__code__ in codes):return False
  return any(f.f_code is ssl.SSLSocket.do_handshake.__code__ and line==1333 and _strict_socket(f.f_locals.get('self'),False) for f,line in frames)
 except (AttributeError,TypeError,OSError,ValueError):return False
def handshake(T,e,stage='CONNECT_ESTABLISHMENT'):
 c=T.classify_handshake(e)
 if c=='UNKNOWN_TRANSPORT' and stage=='CONNECT_ESTABLISHMENT':
  tcp=verified_tcp_failure(T,e)
  if tcp is not None:return entry('CONNECT_TCP',tcp,safe_class(T,e))
  phase=verified_preupgrade_timeout(T,e)
  if phase is not None:return entry(phase[0],phase[1],safe_class(T,e))
 if c=='HTTP_REJECTED':stage='HTTP_UPGRADE'
 elif c=='TLS_OR_PROTOCOL':stage='CONNECT_TLS_HANDSHAKE' if stage=='CONNECT_ESTABLISHMENT' and verified_tls_handshake_eof(T,e) else 'CONNECT_TLS_OR_PROTOCOL'
 # Bare timeout without structured pinned TCP-phase witness remains permanent.
 return entry(stage,c if c in PERMANENT else 'UNKNOWN_TRANSPORT',safe_class(T,e))
def receive(T,e,established,close_seen=False):
 if close_seen and not isinstance(e,T.ReceiveOutcome):return entry('ESTABLISHED_RECEIVE','EXPLICIT_CLOSE_HOLD',safe_class(T,e))
 if not established:return entry('ESTABLISHED_RECEIVE','UNKNOWN_TRANSPORT',safe_class(T,e))
 if isinstance(e,T.ReceiveOutcome):
  c=T.classify(e);x=e.exception_class if type(e.exception_class) is str and e.exception_class in CLASSES else 'OTHER'
  if close_seen and c in TRANSIENT:c='EXPLICIT_CLOSE_HOLD'
 elif isinstance(e,TimeoutError):c='TRANSPORT_TIMEOUT';x=safe_class(T,e)
 else:c='UNKNOWN_TRANSPORT';x=safe_class(T,e)
 return entry('ESTABLISHED_RECEIVE',c if c in TRANSIENT|PERMANENT else 'UNKNOWN_TRANSPORT',x)
def run_synthetic(*,G,T,connector,writer_factory,feed_factory,advance,clock,scope,max_reads):
 # Test harness only. A distinct reviewed future service wrapper must bind genuine authority,
 # source, lock, journal guard and capacity. No actual route constructed by this module.
 if scope!='SOURCE_ONLY_SYNTHETIC' or type(max_reads) is not int or not 1<=max_reads<=10:raise ValueError('SYNTHETIC_ONLY')
 return run_core(G=G,T=T,connector=connector,writer_factory=writer_factory,feed_factory=feed_factory,advance=advance,clock=clock,max_reads=max_reads)

def run_core(*,G,T,connector,writer_factory,feed_factory,advance,clock,max_reads=None,max_committed=None,on_commit=None,pre_connect=None,absolute_end=None,on_local_timing=None):
 # No connector or actual authority inside this reusable loop; real caller must be independently gated.
 # None runs until the preexisting rotation deadline (no additional connection or retry).
 records=[];ws=None;writer=None;opened=False;exc=(None,None,None);calls=0;connected=False;committed=0
 try:
  if pre_connect is not None:
   try:pre_connect()
   except Exception as e:records.append(entry('LOCAL_PREPARATION','LOCAL_PREPARATION',safe_class(T,e)));return finalize(records,calls,connected)
  try:calls+=1;ws=connector()
  except Exception as e:records.append(handshake(T,e));return finalize(records,calls,connected)
  try:
   if ws.connected is not True or ws.getstatus()!=101:
    records.append(entry('HTTP_UPGRADE','UNKNOWN_TRANSPORT'));return finalize_after_close(records,calls,connected,ws,T)
   connected=True
  except Exception as e:records.append(handshake(T,e,'HTTP_UPGRADE'));return finalize_after_close(records,calls,connected,ws,T)
  try:
   cn=clock.monotonic_ns();cw=clock.time_ns();rotate=cn+G.ROTATE_SECONDS*10**9
   if absolute_end is not None:rotate=min(rotate,absolute_end)
  except Exception as e:records.append(entry('LOCAL_CLOCK','LOCAL_PREPARATION',safe_class(T,e)));return finalize_after_close(records,calls,connected,ws,T)
  try:writer=writer_factory(cn,cw);w=writer.__enter__();opened=True
  except Exception as e:records.append(entry('LOCAL_WRITER_OPEN','DURABILITY_UNKNOWN',safe_class(T,e)));return finalize_after_close(records,calls,connected,ws,T)
  try:
   try:
    elapsed=clock.monotonic_ns()-cn
    if on_local_timing is not None:on_local_timing('writer_open_ns',elapsed)
    if not 0<=elapsed<=10*10**9:raise ValueError('LOCAL_WRITER_OPEN_DELAY')
    feed=feed_factory(ws)
   except Exception as e:records.append(entry('LOCAL_PREPARATION','LOCAL_PREPARATION',safe_class(T,e)));exc=sys.exc_info()
   if not records:
    reads=0
    while max_reads is None or reads<max_reads:
     reads+=1
     try:now=clock.monotonic_ns()
     except Exception as e:records.append(entry('LOCAL_CLOCK','LOCAL_PREPARATION',safe_class(T,e)));exc=sys.exc_info();break
     if now>=rotate:records.append(entry('NORMAL_ROTATION','NORMAL_CONNECTION_ROTATION'));break
     # Establishment proof must precede any bare timeout classification. Existing T.Feed
     # handles explicit closes, handshake exceptions and verified transport details.
     established=connected and ws.connected is True and ws.sock is not None and not ws.close_frame_observed
     if not established:records.append(entry('ESTABLISHED_RECEIVE','UNKNOWN_TRANSPORT'));break
     try:wire=feed.recv(min(G.RECV_TIMEOUT,max(.01,(rotate-now)/1e9)))
     except Exception as e:records.append(receive(T,e,established,ws.close_frame_observed is True));break
     try:rx=clock.monotonic_ns();wall=clock.time_ns()
     except Exception as e:records.append(entry('LOCAL_CLOCK','LOCAL_PREPARATION',safe_class(T,e)));exc=sys.exc_info();break
     if rx>=rotate:records.append(entry('NORMAL_ROTATION','NORMAL_CONNECTION_ROTATION'));break
     if wire=='':records.append(entry('ESTABLISHED_RECEIVE','SOURCE_UNKNOWN_CLOSE'));break
     if G.shutdown_message(wire):records.append(entry('ESTABLISHED_RECEIVE','SOURCE_SHUTDOWN'));break
     try:
      z=w.observe(wire,wall,rx,advance)
      elapsed=clock.monotonic_ns()-rx
      if on_local_timing is not None:on_local_timing('writer_observe_ns',elapsed)
      if not 0<=elapsed<=10*10**9:raise ValueError('LOCAL_PERSISTENCE_DELAY')
      if z['status'] in ('UNCLOSED_NOT_STORED','REPLAY_NO_RECOMPUTE'):continue
      if z['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER':
       if z['witness_persisted'] is not True:raise ValueError('WITNESS_MISSING')
       committed+=1
       if on_commit is not None:on_commit(committed,rotate,z["segment_started"])
       if max_committed is not None and committed>=max_committed:
        records.append(entry('NORMAL_ROTATION','NORMAL_CONNECTION_ROTATION'));break
       continue
      records.append(entry('LOCAL_PERSISTENCE','CAPACITY_HOLD' if z['status']=='HOLD_CAPACITY_NO_PRUNE' else 'JOURNAL_HOLD'));break
     except Exception as e:records.append(entry('LOCAL_PERSISTENCE','DURABILITY_UNKNOWN',safe_class(T,e)));exc=sys.exc_info();break
    else:records.append(entry('NORMAL_ROTATION','NORMAL_CONNECTION_ROTATION')) # bounded synthetic budget only
  except Exception as e:records.append(entry('LOCAL_PREPARATION','LOCAL_PREPARATION',safe_class(T,e)));exc=sys.exc_info()
  finally:
   if opened:
    try:
     # A transport interruption must not look like a clean normal closure.
     closeargs=exc
     if exc[0] is None and records and records[-1]['category'] in TRANSIENT-{'NORMAL_CONNECTION_ROTATION'}:
      closeargs=(InterruptedError,InterruptedError('SOURCE_INTERRUPTED'),None)
     close_started=clock.monotonic_ns();writer.__exit__(*closeargs)
     elapsed=clock.monotonic_ns()-close_started
     if on_local_timing is not None:on_local_timing('writer_close_ns',elapsed)
     if not 0<=elapsed<=10*10**9:raise ValueError('LOCAL_CLOSE_DELAY')
    except Exception as e:records.append(entry('LOCAL_WRITER_CLOSE','DURABILITY_UNKNOWN',safe_class(T,e)))
  return finalize_after_close(records,calls,connected,ws,T)
 except Exception as e:
  records.append(entry('LOCAL_PREPARATION','LOCAL_PREPARATION',safe_class(T,e)))
  return finalize_after_close(records,calls,connected,ws,T)
def finalize_after_close(records,calls,connected,ws,T):
 if ws is not None:
  try:ws.shutdown()
  except Exception as e:records.append(entry('TRANSPORT_CLOSE','DURABILITY_UNKNOWN',safe_class(T,e)))
 return finalize(records,calls,connected)
def finalize(records,calls,connected):
 # Any permanent finding takes precedence, preserve previous stage receipt(s). No retry performed.
 category=next((x['category'] for x in records if x['category'] in PERMANENT),records[-1]['category'])
 return {'schema':'df-fr/source-stage-technical-synthetic/v1','scope':'SOURCE_ONLY_SYNTHETIC','attempt_count':calls,'verified_101':connected,'events':records,'category':category,'would_exit':78 if category in PERMANENT else 75,'actual_connection_authorized':False,'raw_market_values_output':0,'economic_values_output':0}
def save_private(root,receipt):
 # Local receipt, O_EXCL; never accept raw fields or write existing runtime paths.
 expected=H/'df-fr-spot-stage-transport-diagnostic-20270101-source-only-r3'
 if root!=expected or root.resolve()!=root or stat.S_IMODE(root.stat().st_mode)!=0o700:raise ValueError('PRIVATE_SOURCE_ONLY_ROOT')
 if type(receipt) is not dict or set(receipt)!={'schema','scope','attempt_count','verified_101','events','category','would_exit','actual_connection_authorized','raw_market_values_output','economic_values_output'}:raise ValueError('RECEIPT_SHAPE')
 if any(type(receipt[k]) is not str for k in ('schema','scope','category')) or any(type(receipt[k]) is not int for k in ('attempt_count','would_exit','raw_market_values_output','economic_values_output')) or type(receipt['verified_101']) is not bool or receipt['actual_connection_authorized'] is not False:raise ValueError('RECEIPT_SHAPE')
 if receipt['attempt_count']!=1 or receipt['raw_market_values_output']!=0 or receipt['economic_values_output']!=0 or type(receipt['events']) is not list or not 1<=len(receipt['events'])<=3:raise ValueError('RECEIPT_SHAPE')
 for x in receipt['events']:
  if type(x) is not dict or set(x)!={'stage','category','exception_class'} or any(type(v) is not str for v in x.values()):raise ValueError('EVENT_SHAPE')
 if receipt!=finalize([entry(x['stage'],x['category'],x['exception_class']) for x in receipt['events']],receipt['attempt_count'],receipt['verified_101']):raise ValueError('RECEIPT_MISMATCH')
 p=root/'synthetic-stage-receipt.json';fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(receipt,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(root,os.O_DIRECTORY);os.fsync(fd);os.close(fd)
