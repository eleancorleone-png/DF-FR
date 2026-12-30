"""One same-endpoint diagnostic; no receive, no strategy, no retries."""
import os,sys,json,ssl,socket,errno,logging,subprocess,urllib.request,hashlib,time,shlex
from pathlib import Path
from contextlib import ExitStack,redirect_stdout,redirect_stderr
R=Path(__file__).resolve().parent
PREV=Path.home()/'df-fr-market-scale-combined-spot-renewal-r1-20261230-private'
PIN='ede8e4567c0f1663c05466a157d1d2f8269aa1e20ec68519418f1eabf30254d0'
UNITPIN='5c20f2a6bd5f882edb9df0aaba7b527226fbb0a465ce1957e0925b5e172c328a'
UNIT='df-fr-spot-combined-renewal-r2r1.service'
def need(x):
 if not x:raise ValueError('DIAGNOSTIC_GUARD')
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
def state():
 return dict(z.split('=',1) for z in subprocess.check_output(['systemctl','--user','show',UNIT,'-p','ActiveState','-p','SubState','-p','MainPID','-p','NRestarts','-p','ExecMainStatus','-p','Result','-p','InvocationID','-p','FragmentPath'],text=True,timeout=5).splitlines())
def environment_match():
 keys=('http_proxy','https_proxy','all_proxy','no_proxy','HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','NO_PROXY','SSL_CERT_FILE','SSL_CERT_DIR')
 unit_raw=subprocess.check_output(['systemctl','--user','show',UNIT,'-p','Environment','-p','EnvironmentFiles','-p','UnsetEnvironment','-p','DropInPaths'],text=True,timeout=5)
 unit=dict(x.split('=',1) for x in unit_raw.splitlines())
 need(not any(unit.get(k,'') for k in ('EnvironmentFiles','UnsetEnvironment','DropInPaths')))
 overrides=dict(token.split('=',1) for token in shlex.split(unit['Environment']))
 need(not set(overrides).intersection(keys))
 raw=subprocess.check_output(['systemctl','--user','show-environment'],text=True,timeout=5)
 manager={}
 for line in raw.splitlines():
  k,sep,v=line.partition('=')
  if sep and k in keys:
   vals=shlex.split(v)
   need(len(vals)<=1)
   manager[k]=vals[0] if vals else ''
 need(all((k in os.environ)==(k in manager) and os.environ.get(k)==manager.get(k) for k in keys))
 return len(keys),sum(k in manager for k in keys)
def fixed():
 need(sha(PREV/'renewal_r2r1.py')==PIN and sha(PREV/UNIT)==UNITPIN)
 sys.path.insert(0,str(PREV));import renewal_r2r1 as n
 r=n.fixed();c=r.original();mods=c.modules();p,t,s,j,b,m=mods
 old,pre=n.exact_old(r,c);proof=n.old_guard(r,c,mods,old)
 cfg=n.current_config(r,c,mods,old,pre)[2]
 st=state()
 need(st['ActiveState']==st['SubState']=='failed' and st['MainPID']=='0' and st['ExecMainStatus']=='78' and st['Result']=='exit-code' and st['NRestarts']=='1')
 need(Path(st['FragmentPath']).resolve()==(PREV/UNIT).resolve())
 need(p.websocket.__version__=='1.9.2' and not urllib.request.getproxies())
 environment_match()
 need(c.private(PREV/'renewal-technical.json')['requests']==1)
 need(not (R/'attempt.json').exists() and not (R/'receipt.json').exists())
 a=c.private(PREV/'epochs'/'epoch-001'/'technical.json');b2=c.private(PREV/'epochs'/'epoch-002'/'technical.json')
 need(a['status']=='NORMAL_ROTATION' and a['cumulative_witnesses']==240 and b2['status']=='HOLD_SOURCE_OR_DURABILITY' and b2['attempts']==1 and b2['handshake_101']==b2['frames']==0 and b2['restart_allowed'] is False)
 need(proof=={'epoch_count':12,'total_witnesses':2640})
 need(len(cfg['symbols'])==len(set(cfg['symbols']))==30 and cfg['symbols']==old['symbols'])
 transitive={str(f):v for f,v in {**p.PINS,**p.G.PINS,**p.C.PINS}.items()}
 need(old['transitive_sources']==transitive and all(Path(k).is_file() and not Path(k).is_symlink() and sha(Path(k))==v for k,v in transitive.items()))
 return n,r,c,mods,cfg,st
def expected(c):
 return {'scope':'ONE_OWNER_AUTHORIZED_SAME_ENDPOINT_HANDSHAKE_ONLY','diagnostic_code_sha256':sha(Path(__file__)),'renewal_binding_private_sha256':c.sha(PREV/'binding.private.json'),'attempt_budget':1,'market_receive_budget':0}
def locked_preflight(n,r,c,mods,cfg,st,stack):
 p,t,s,j,b,m=mods
 n.locked(n.OLD/'service.writerlock',stack);n.locked(PREV/'service.writerlock',stack)
 for q in cfg['symbols']:n.locked(p.ROOT/'source-fences'/(q+'.lock'),stack)
 # All old and new sources remain exact, including every prior source identity:
 old,pre=n.exact_old(r,c);proof=n.old_guard(r,c,mods,old)
 need(n.current_config(r,c,mods,old,pre)[2]==cfg)
 need(st==state())
 environment_match()
 url=c.WS+'/'.join(q.lower()+'@kline_1m' for q in cfg['symbols'])
 j.R=PREV;total=0
 for i,q in enumerate(cfg['symbols']):
  lane=PREV/'lanes'/('lane-%03d'%i)/'live.sqlite'
  v=j.status(lane,source=url+'#lane='+q)
  need(v['sqlite_integrity_pass'] and v['sessions']==1 and v['active_sessions']==v['hold_segments']==v['interrupted_segments']==0 and v['closed_unique_records']==v['persisted_commit_witnesses'])
  total+=v['persisted_commit_witnesses']
 need(total==240)
 return url
def classify(ex,w):
 # Match types, never render exception strings or unknown class names.
 name='UNCLASSIFIED_EXCEPTION';category='UNKNOWN';status=None;error_number=None
 xmap=((w.WebSocketAddressException,'DNS_ADDRESS','WebSocketAddressException'),(socket.gaierror,'DNS_ADDRESS','gaierror'),(ssl.SSLCertVerificationError,'TLS_CERTIFICATE','SSLCertVerificationError'),(ssl.SSLError,'TLS','SSLError'),(w.WebSocketTimeoutException,'TIMEOUT','WebSocketTimeoutException'),(TimeoutError,'TIMEOUT','TimeoutError'),(w.WebSocketBadStatusException,'HTTP_STATUS','WebSocketBadStatusException'),(ConnectionRefusedError,'SOCKET_CONNECT','ConnectionRefusedError'),(ConnectionResetError,'SOCKET_CONNECT','ConnectionResetError'),(ConnectionAbortedError,'SOCKET_CONNECT','ConnectionAbortedError'),(w.WebSocketProxyException,'PROXY_POLICY','WebSocketProxyException'),(w.WebSocketConnectionClosedException,'SOCKET_CLOSED','WebSocketConnectionClosedException'),(w.WebSocketException,'WEBSOCKET_PROTOCOL_OR_OTHER','WebSocketException'),(OSError,'SOCKET_OR_OS','OSError'))
 for typ,cat,label in xmap:
  if isinstance(ex,typ):
   category,name=cat,label;break
 if category=='HTTP_STATUS':
  v=getattr(ex,'status_code',None)
  if type(v)is int and 100<=v<=599:status=v
 if category in ('SOCKET_CONNECT','SOCKET_OR_OS'):
  v=getattr(ex,'errno',None)
  if type(v)is int and v in {errno.ECONNREFUSED,errno.ECONNRESET,errno.ECONNABORTED,errno.ENETUNREACH,errno.EHOSTUNREACH,errno.ETIMEDOUT,errno.EPIPE}:error_number=v
 return {'category':category,'exception_class':name,'http_status':status,'errno':error_number}
def probe(t,w,url):
 ws=None;out=None
 try:
  w.enableTrace(False)
  ws=t.connect(url,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
  status=ws.getstatus()
  if ws.connected and status==101:out={'category':'HANDSHAKE_101','exception_class':None,'http_status':101,'errno':None}
  else:out={'category':'UNEXPECTED_HANDSHAKE','exception_class':None,'http_status':status if type(status)is int and 100<=status<=599 else None,'errno':None}
 except Exception as ex:out=classify(ex,w)
 finally:
  if ws is not None:
   try:ws.shutdown()
   except Exception:out['shutdown']='UNKNOWN'
   else:out['shutdown']='PASS'
  else:out['shutdown']='NO_SOCKET_RETURNED'
 return out
def main():
 n,r,c,mods,cfg,st=fixed();p,t,s,j,b,m=mods
 with ExitStack() as stack:
  url=locked_preflight(n,r,c,mods,cfg,st,stack)
  if sys.argv[1:]==['preflight']:
   print(json.dumps({'status':'PASS_LOCAL_PREFLIGHT_ONLY','lanes':30,'fences':32,'environment_keys_equal':environment_match()[0],'environment_keys_present':environment_match()[1],'market_requests':0,'market_values_output':0}));return 0
  need(sys.argv[1:]==['run'] and c.private(R/'authorized.json')==expected(c))
  c.save(R/'attempt.json',{'scope':'ONE_SAME_ENDPOINT_HANDSHAKE_ONLY','attempts_reserved':1,'retries':0})
  # Suppress library diagnostics; never read, emit, or persist headers, body, URL, or data.
  logging.disable(logging.CRITICAL)
  with open(os.devnull,'w') as sink,redirect_stdout(sink),redirect_stderr(sink):
   result=probe(t,p.websocket,url)
  result.update({'status':'ONE_HANDSHAKE_DIAGNOSTIC_ONLY','attempts_reserved':1,'market_reads':0,'market_values_output':0,'real_orders':0})
  c.save(R/'receipt.json',result)
 print(json.dumps(result,sort_keys=True));return 0
if __name__=='__main__':
 os.umask(0o077);sys.dont_write_bytecode=True
 try:sys.exit(main())
 except Exception:print('HOLD_DIAGNOSTIC_GUARD_OR_PERSISTENCE_NO_RETRY');sys.exit(78)

