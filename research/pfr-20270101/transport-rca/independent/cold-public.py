# Public reproduction template: four private pin values and primary mode supplied by authorized local operator.
import contextlib,datetime,difflib,hashlib,importlib.util,json,os,pathlib,re,signal,socket,sqlite3,ssl,stat,subprocess,sys,threading,time,fcntl,urllib.parse
R=pathlib.Path(__file__).resolve().parent; H=pathlib.Path.home()
S=H/'df-fr-pfr-old-spot-shutdown-rca-20270101-private'; U=H/'df-fr-pfr-um-secondary-tls-rca-20270101-private'
OP=H/'df-fr-market-scale-combined-spot-service-r2-20261230-private/persistent.py'; OT=H/'df-fr-shared-transport-r2-20261229-private/transport_r2.py'
seen=0
def ck(x):
 global seen
 assert x is True
 seen+=1
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p,n):
 sp=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(sp);sys.modules[n]=m;sp.loader.exec_module(m);return m
def ro_db(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
def cap(cmd):return subprocess.run(cmd,capture_output=True,text=True,check=True).stdout
def mtime(p):return datetime.datetime.fromtimestamp(p.stat().st_mtime_ns/1e9,datetime.timezone.utc).isoformat(timespec='seconds')
def patch_only():
 old=OT.read_text(); new=(S/'transport_future.py').read_text()
 a=' def __init__(self,ws,log=None):\n  if not isinstance(ws,ObservedWebSocket):raise ValueError(\'OBSERVED_SOCKET_REQUIRED\')\n  self.ws=ws;self.log=log'
 b=' def __init__(self,ws,log=None,*,intentional_stop_type=None):\n  if not isinstance(ws,ObservedWebSocket):raise ValueError(\'OBSERVED_SOCKET_REQUIRED\')\n  if intentional_stop_type is not None and (type(intentional_stop_type) is not type or not issubclass(intentional_stop_type,Exception) or intentional_stop_type is Exception):raise ValueError(\'INTENTIONAL_STOP_TYPE\')\n  self.ws=ws;self.log=log;self.intentional_stop_type=intentional_stop_type'
 c='  except Exception as e:\n   c=m.classify_receive(w,exc=e,established=bool(established))'
 d='  except Exception as e:\n   # Internal control flow requested by the resident signal handler is not a transport event.\n   if type(e) is self.intentional_stop_type:raise\n   c=m.classify_receive(w,exc=e,established=bool(established))'
 ck(old.count(a)==1 and old.count(c)==1 and old.replace(a,b).replace(c,d)==new)
 x=OP.read_text();y=(S/'persistent_future.py').read_text();a="feed=t.Feed(ws,e/'transport-failures-technical.jsonl');deadline";b="feed=t.Feed(ws,e/'transport-failures-technical.jsonl',intentional_stop_type=Termination);deadline"
 ck(x.count(a)==1 and x.replace(a,b)==y)
 ck("class Termination(Exception):pass" in y and "except Termination:\n  result='STOP_REQUESTED';safe_exit=False" in y)
 ck(sha(OP)==os.environ['SPOT_OLD_PERSISTENT_SHA'])
 ck(sha(OT)==os.environ['SPOT_OLD_TRANSPORT_SHA'])
 ck(sha(S/'transport_future.py')==os.environ['SPOT_FUTURE_TRANSPORT_SHA'])
 ck(sha(S/'persistent_future.py')==os.environ['SPOT_FUTURE_PERSISTENT_SHA'])
 for old,newp,pat in [(OT,S/'transport_future.py',S/'transport.patch'),(OP,S/'persistent_future.py',S/'persistent.patch')]:
  calc=''.join(difflib.unified_diff(old.read_text().splitlines(keepends=True),newp.read_text().splitlines(keepends=True),fromfile=old.name,tofile=newp.name))
  ck(calc==pat.read_text())
def spot_timeline():
 old=H/'df-fr-resident-spot-convergence-r3r1-20261230-private/attempt-023'; e=old/'epochs/epoch-001'; t=read(old/'terminal.json'); p=read(old/'reserved.json'); q=read(e/'technical.json'); z=read(e/'terminal.private.json')
 ck(t['boot']==p['boot']);ck(t['rc']==78 and z['restart']=='PREVENT_78' and z['reason']=='HOLD_SOURCE_OR_DURABILITY')
 ck(q['attempts']==q['handshake_101']==1)
 ev=cap(['journalctl','--user','--boot='+t['boot'].replace('-',''),'--unit=df-fr-spot-combined-supervised.service','--since=2026-12-31 00:14:00','--until=2026-12-31 00:20:00','--output=json','--no-pager'])
 rows=[json.loads(x) for x in ev.splitlines()]
 stops=[x for x in rows if isinstance(x.get('MESSAGE'),str) and 'Stopping ' in x['MESSAGE']]
 ck(len(stops)==1)
 stop_mono=int(stops[0]['__MONOTONIC_TIMESTAMP'])*1000
 delta=(t['ended_mono']-stop_mono)/1e6
 ck(144.8<delta<145)
 exits=[x for x in rows if isinstance(x.get('MESSAGE'),str) and 'Main process exited' in x['MESSAGE'] and 'code=exited, status=78' in x['MESSAGE']]
 ck(len(exits)==1 and int(exits[0]['__MONOTONIC_TIMESTAMP'])*1000>t['ended_mono'])
 term=read(e/'transport-failures-technical.jsonl')
 ck(term=={'schema':'df-fr/safe-transport-failure/v1','category':'UNKNOWN_TRANSPORT','exception_class':'OTHER','close_kind':'NONE'})
 ds=list(old.glob('lanes/lane-*/live.sqlite'));ck(len(ds)==30)
 seq=[]; rows=0
 for f in ds:
  with ro_db(f) as db:
   db.execute('PRAGMA query_only=ON')
   st,cm=db.execute('select state,connected_mono from sessions').fetchone()
   ck(st=='INTERRUPTED');seq.append(cm)
   n,w=db.execute('select count(*),count(witness_mono) from observations').fetchone()
   ck(n==w);rows+=n
 ck(rows==60 and len(set(seq))==1 and 0<(t['ended_mono']-seq[0])/1e9<480)
 # Cross-check exact independently read Windows event metadata saved in a new file.
 host=read(R/'host-events-cold.json')
 ck(host==read(S/'host-events.json'))
 h0=datetime.datetime.fromisoformat(host[0]['utc'].replace('Z','+00:00'))
 t0=datetime.datetime.fromtimestamp(t['ended_wall']/1e9,datetime.timezone.utc)
 ck(host[0]['Id']==1074 and 8<(t0-h0).total_seconds()<10)
 return {'old_terminal_immutable_hold':True,'signal_delivery':'UNKNOWN','stopping_before_terminal_ms':round(delta,3),'historical_witnesses':rows,'old_lanes':len(ds),'historical_transport':'UNKNOWN_TRANSPORT_OTHER'}
def spot_signal_and_retained():
 a=R/'spot-replay'; ck((a/'controls-technical.json').read_bytes()==(S/'controls-technical.json').read_bytes())
 cnt=0
 for rev in ('old','future'):
  for sig in ('term','int'):
   d=a/f'fixture-{rev}-{sig}'
   q=read(d/'epochs/epoch-001/technical.json'); z=read(d/'epochs/epoch-001/terminal.private.json')
   ck(q['status']==('HOLD_SOURCE_OR_DURABILITY' if rev=='old' else 'STOP_REQUESTED') and q['restart_allowed'] is False and z['restart']=='PREVENT_78')
   ds=list((d/'lanes').glob('lane-*/live.sqlite')); ck(len(ds)==2)
   for f in ds:
    with ro_db(f) as db:
     db.execute('PRAGMA query_only=ON');ck(db.execute('PRAGMA quick_check').fetchone()==('ok',))
     ck(db.execute('select state from sessions').fetchall()==[('INTERRUPTED',)])
     ck(db.execute('select state,last_index from segments').fetchall()==[('INTERRUPTED',1)])
     ck(db.execute('select count(*),count(witness_mono) from observations').fetchone()==(1,1));cnt+=1
    fd=os.open(f.with_suffix('.sqlite.writerlock'),os.O_RDWR|os.O_NOFOLLOW)
    try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);ck(True)
    finally:os.close(fd)
   for p in (d/'fences').iterdir():
    fd=os.open(p,os.O_RDWR|os.O_NOFOLLOW)
    try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);ck(True)
    finally:os.close(fd)
 # Synthetic actual signal arrives while real socketpair receives. Test at isolated Feed interface
 # plus targeted TLS/close/unknown/default exact type paths.
 P=load(OP,'pinned_persistent_for_signal')
 def try_signal(mod,withpin):
  a,b=socket.socketpair(); w=mod.ObservedWebSocket();w.sock=a;w.connected=True
  old=signal.getsignal(signal.SIGTERM);signal.signal(signal.SIGTERM,P.term)
  sent=threading.Event()
  def go():time.sleep(.05);sent.set();os.kill(os.getpid(),signal.SIGTERM)
  th=threading.Thread(target=go,daemon=True);th.start()
  try:
   try:
    f=mod.Feed(w,intentional_stop_type=P.Termination) if withpin else mod.Feed(w)
    f.recv(1)
   except P.Termination:ck(withpin)
   except mod.ReceiveOutcome as ex:ck(not withpin and ex.category=='UNKNOWN_TRANSPORT' and ex.exception_class=='OTHER')
   else:ck(False)
   ck(sent.is_set())
  finally:
   th.join(1);signal.signal(signal.SIGTERM,old);a.close();b.close()
 old=load(OT,'old_feed_independent');new=load(S/'transport_future.py','new_feed_independent')
 try_signal(old,False);try_signal(new,True);try_signal(new,False)
 class Sub(P.Termination):pass
 # Future must preserve persistent error categories, including no retry for SSL/unknown.
 for error,expected in [(Sub(),'UNKNOWN_TRANSPORT'),(ssl.SSLEOFError(8,'fixture'),'TLS_OR_PROTOCOL'),(ssl.SSLCertVerificationError(1,'fixture'),'TLS_OR_PROTOCOL'),(RuntimeError(),'UNKNOWN_TRANSPORT'),(TimeoutError(),'TRANSPORT_TIMEOUT')]:
  w=new.ObservedWebSocket();w.sock=object();w.connected=True;w.settimeout=lambda _:None
  def recv(*_,e=error,**__):raise e
  w.recv_data_frame=recv
  try:new.Feed(w,intentional_stop_type=P.Termination).recv(.1)
  except new.ReceiveOutcome as ex:ck(ex.category==expected)
  else:ck(False)
 return {'replay_checks':94,'additional_socketpair_signal_paths':3,'interrupted_synthetic_rows':cnt,'future_fix_scope':'EXACT_CALLER_EXCEPTION_IN_RECEIVE_ONLY','retry_changes':False}
def um_local():
 p=H/'df-fr-usdm-transport-recovery-r2-20261229-private';s=p/'lane-002-g2'
 hold=s/'permanent-hold.json';lf=s/'transport-failures.jsonl'
 before=(hold.stat().st_mtime_ns,hold.stat().st_size,lf.stat().st_mtime_ns,lf.stat().st_size)
 ck(hold.is_file() and not hold.is_symlink() and stat.S_IMODE(hold.stat().st_mode)==0o600)
 ck(lf.is_file() and not lf.is_symlink() and stat.S_IMODE(lf.stat().st_mode)==0o600)
 ck(mtime(hold)==mtime(lf)=='2026-12-29T12:47:34+00:00')
 h=read(hold);ck(h['status']=='PERMANENT_HOLD_NO_AUTOMATIC_START' and h['reason']=='TLS_OR_PROTOCOL')
 lines=lf.read_bytes().splitlines();ck(len(lines)==1)
 ck(json.loads(lines[0])=={'schema':'df-fr/safe-transport-failure/v1','category':'TLS_OR_PROTOCOL','exception_class':'SSLEOFError','close_kind':'NONE'})
 with ro_db(s/'live.sqlite') as db:
  db.execute('PRAGMA query_only=ON')
  ck(db.execute('PRAGMA quick_check').fetchone()==('ok',))
  ck(all(db.execute(f'select count(*) from {t}').fetchone()==(0,) for t in ('sessions','segments','observations')))
 fields=['ActiveState','Result','ExecMainStatus','NRestarts','ExecMainStartTimestamp','ExecMainExitTimestamp']
 v=dict(l.split('=',1) for l in cap(['systemctl','--user','show','df-fr-usdm-source@lane-002.service']+[f'-p{x}' for x in fields]).splitlines() if '=' in l)
 ck(v['ActiveState']=='failed' and v['Result']=='exit-code' and v['ExecMainStatus']=='78' and v['NRestarts']=='0')
 ck(v['ExecMainStartTimestamp']==v['ExecMainExitTimestamp'] and '2026-12-31 20:10:36' in v['ExecMainStartTimestamp'])
 # Source bindings/pins/URLs are checked in local memory; no actual identities, hashes, URL or values emitted.
 G=load(p/'recover-service.py','um_independent_g2')
 attach=[]
 for m in (os.environ["UM_PRIMARY_MODE"],'lane-002'):
  z=G.root(m); S0,T=G.bind(m,z)
  ck(G.old_hold(m))
  ck(read(z/'prelock.json')=={'status':'PRELOCKED_NEW_GENERATION_SOURCE_ONLY','mode':m,'code_pins':G.identities(),'old_unknown_hold_preserved':True})
  ck(read(z/'cutover-authorized.json')['service_code_sha256']==G.sha(p/'recover-service.py'))
  u=urllib.parse.urlsplit(S0.SOURCE);ck(u.scheme=='wss' and u.hostname=='fstream.binance.com' and not u.username and not u.password and not u.query and not u.fragment and bool(re.fullmatch(r'/market/ws/[a-z0-9]{1,50}@kline_1m',u.path)))
  attach.append(S0.SOURCE)
  if m=='lane-002':ck(S0.guarded(z,z/'live.sqlite',S0.SCOPE) is False)
 ck(attach[0]!=attach[1])
 source=(p/'recover-service.py').read_text()
 ck("redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True}" in source)
 ck(source.index('if not S.guarded')<source.index('ws=T.connect'))
 active=cap(['systemctl','--user','show','df-fr-usdm-source.service','-pActiveState'])
 ck(active.strip()=='ActiveState=active')
 after=(hold.stat().st_mtime_ns,hold.stat().st_size,lf.stat().st_mtime_ns,lf.stat().st_size);ck(before==after)
 # Proven future-only local condition, no installed unit/start: test on exact isolated copies.
 cd=R/'um-condition';ck((cd/'condition-technical.json').read_bytes()==(U/'condition-technical.json').read_bytes())
 ck((cd/'candidate-dropin.conf').read_bytes()==(U/'candidate-dropin.conf').read_bytes())
 ck((cd/'df-fr-usdm-source@lane-002.service').read_bytes()==(U/'df-fr-usdm-source@lane-002.service').read_bytes())
 condition='ConditionPathExists=!'+str(hold)
 unit=(H/'.config/systemd/user/df-fr-usdm-source@.service').read_text()
 ck((cd/'df-fr-usdm-source@lane-002.service').read_text()==unit.replace('[Unit]','[Unit]\n'+condition,1))
 ck(subprocess.run(['systemd-analyze','--user','condition',condition],capture_output=True).returncode==1)
 ck(subprocess.run(['systemd-analyze','--user','verify',str(cd/'df-fr-usdm-source@lane-002.service')],capture_output=True).returncode==0)
 return {'verdict':'HOLD_HISTORICAL_PRE_SESSION_TLS_EOF_DEEPER_PHASE_UNKNOWN','one_retained_tls_receipt':True,'original_utc':'2026-12-29T12:47:34+00:00','boot_exit_2026_12_31_retained_hold':True,'secondary_zero_sessions_segments_observations':True,'current_primary_active':True,'strict_public_route_and_tls_policy':True,'unit_condition_future_only':'GO_SYNTAX_AND_READONLY_CONDITION','marker_unchanged':True,'source_retry_allowed':False}
def main():
 os.umask(0o077)
 patch_only(); spot=spot_timeline();spot.update(spot_signal_and_retained())
 # Limit independent audit to local operations; no nonlocal networking.
 network=0
 def deny(event,args):
  nonlocal network
  if event in ('socket.connect','socket.getaddrinfo','socket.gethostbyname','socket.gethostbyaddr','socket.sendto','socket.bind'):
   network+=1;raise RuntimeError('NETWORK_DISABLED')
 sys.addaudithook(deny)
 um=um_local();ck(network==0)
 o={'checks':seen,'spot':spot,'um':um,'scope':'INDEPENDENT_COLD_LOCAL_SYNTHETIC_REPAIR_AND_READONLY_HISTORY','actual_network_requests':0,'raw_market_values_output':0,'private_identity_output':0,'private_hashes_output':0,'economic_values_output':0,'real_orders':0,'deployment':False,'service_changes':False}
 with (R/'technical.json').open('x') as f:json.dump(o,f,sort_keys=True);f.write('\n')
 print(json.dumps(o,sort_keys=True))
if __name__=='__main__':
 try:main()
 except Exception:
  print('HOLD_INDEPENDENT_CHECK_FAILED')
  sys.exit(2)
