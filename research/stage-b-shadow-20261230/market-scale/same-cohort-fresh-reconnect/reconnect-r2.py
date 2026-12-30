"""One fresh bounded same-cohort reconnect. Never restart either predecessor."""
import os,sys,json,stat,logging,subprocess,urllib.request
from pathlib import Path
from contextlib import ExitStack,redirect_stdout,redirect_stderr
R=Path(__file__).resolve().parent
D=Path.home()/'df-fr-spot-same-endpoint-diagnostic-20261230-private'
FIRST=Path.home()/'df-fr-spot-same-cohort-fresh-reconnect-20261230-private'
FIRSTPIN='f14550b2030a8409fd73163514df8badf7daede0d39072d817e78824082ecf48'
DPIN='d7f11fc9a915e2b605e97296b128dd3d6fdcb87d7335e5f65f26e478966b32b5'
def need(x):
 if not x:raise ValueError('RECONNECT_GUARD')
def fixed():
 import hashlib
 need(hashlib.sha256((D/'diagnostic.py').read_bytes()).hexdigest()==DPIN)
 sys.path.insert(0,str(D));import diagnostic as d
 need(d.sha(d.PREV/'renewal_r2r1.py')==d.PIN and d.sha(d.PREV/d.UNIT)==d.UNITPIN)
 sys.path.insert(0,str(d.PREV));import renewal_r2r1 as n
 r=n.fixed();c=r.original();mods=c.modules()
 p,t,s,j,b,m=mods
 old,pre=n.exact_old(r,c);proof=n.old_guard(r,c,mods,old)
 need(proof=={'epoch_count':12,'total_witnesses':2640})
 cfg=n.current_config(r,c,mods,old,pre)[2];st=d.state()
 need(st['ActiveState']==st['SubState']=='failed' and st['MainPID']=='0' and st['ExecMainStatus']=='78' and st['Result']=='exit-code' and st['NRestarts']=='1')
 need(Path(st['FragmentPath']).resolve()==(d.PREV/d.UNIT).resolve())
 need(p.websocket.__version__=='1.9.2' and not urllib.request.getproxies())
 d.environment_match()
 need(all((D/f).is_file() and not (D/f).is_symlink() and stat.S_IMODE((D/f).stat().st_mode)==0o600 for f in ('authorized.json','attempt.json','receipt.json')))
 need(c.private(D/'authorized.json')==d.expected(c) and c.private(D/'attempt.json')=={'scope':'ONE_SAME_ENDPOINT_HANDSHAKE_ONLY','attempts_reserved':1,'retries':0})
 need(c.private(D/'receipt.json')=={'category':'HANDSHAKE_101','exception_class':None,'http_status':101,'errno':None,'shutdown':'PASS','status':'ONE_HANDSHAKE_DIAGNOSTIC_ONLY','attempts_reserved':1,'market_reads':0,'market_values_output':0,'real_orders':0})
 a=c.private(d.PREV/'epochs'/'epoch-001'/'technical.json');b2=c.private(d.PREV/'epochs'/'epoch-002'/'technical.json')
 need(a['status']=='NORMAL_ROTATION' and a['cumulative_witnesses']==240 and b2['status']=='HOLD_SOURCE_OR_DURABILITY' and b2['attempts']==1 and b2['handshake_101']==b2['frames']==0 and b2['restart_allowed'] is False)
 need(len(cfg['symbols'])==len(set(cfg['symbols']))==30 and cfg['symbols']==old['symbols'])
 transitive={str(f):v for f,v in {**p.PINS,**p.G.PINS,**p.C.PINS}.items()}
 need(old['transitive_sources']==transitive and all(Path(k).is_file() and not Path(k).is_symlink() and d.sha(Path(k))==v for k,v in transitive.items()))
 verify_first(d,c)
 return d,n,r,c,mods,cfg,st
def verify_first(d,c):
 need(d.sha(FIRST/'reconnect.py')==FIRSTPIN)
 need(c.private(FIRST/'attempt.json')=={'scope':'ONE_FRESH_SAME_COHORT_RECONNECT','attempts_reserved':1,'retries':0,'directory_gets':0})
 need(c.private(FIRST/'reconnect-technical.json')=={'status':'ONE_FRESH_BOUNDED_SAME_COHORT_SOURCE_ONLY','r2_exit':78,'restart':False,'directory_gets':0,'logical_connection_calls':0,'connect':None,'market_values_output':0,'real_orders':0})
 need(c.private(FIRST/'start-authorized.json')=={'scope':'ONE_FRESH_BOUNDED_SAME_COHORT_RECONNECT_NO_GET_NO_RETRY','code_sha256':FIRSTPIN,'diagnostic_receipt_private_sha256':c.sha(D/'receipt.json'),'renewal_binding_private_sha256':c.sha(d.PREV/'binding.private.json'),'max_application_connections':1,'directory_gets':0,'no_predecessor_data_copy':True})
 need(not any((FIRST/f).exists() or (FIRST/f).is_symlink() for f in ('epochs','lanes','metadata.private.json','binding.private.json')))
def expected(d,c):
 return {'scope':'ONE_FRESH_BOUNDED_SAME_COHORT_RECONNECT_NO_GET_NO_RETRY','code_sha256':d.sha(Path(__file__)),'diagnostic_receipt_private_sha256':c.sha(D/'receipt.json'),'renewal_binding_private_sha256':c.sha(d.PREV/'binding.private.json'),'first_preparation_failure_private_sha256':c.sha(FIRST/'reconnect-technical.json'),'max_application_connections':1,'directory_gets':0,'no_predecessor_data_copy':True}
def terminal_check(d,n,r,c,mods,cfg,st):
 p,t,s,j,b,m=mods
 old,pre=n.exact_old(r,c);proof=n.old_guard(r,c,mods,old)
 need(proof=={'epoch_count':12,'total_witnesses':2640} and st==d.state())
 verify_first(d,c)
 need(n.current_config(r,c,mods,old,pre)[2]==cfg)
 need(d.environment_match()[0]==10 and len(cfg['symbols'])==30)
 url=c.WS+'/'.join(q.lower()+'@kline_1m' for q in cfg['symbols'])
 j.R=d.PREV;total=0
 for i,q in enumerate(cfg['symbols']):
  db=d.PREV/'lanes'/('lane-%03d'%i)/'live.sqlite';v=j.status(db,source=url+'#lane='+q)
  need(v['sqlite_integrity_pass'] and v['sessions']==1 and v['active_sessions']==v['hold_segments']==v['interrupted_segments']==0 and v['closed_unique_records']==v['persisted_commit_witnesses'])
  total+=v['persisted_commit_witnesses']
 need(total==240)
 return c,mods,cfg
def wrap_connect(d,t,w,original,calls):
 def once(url,**kwargs):
  need(not calls)
  calls.append({'category':'CONNECT_UNRETURNED','exception_class':None,'http_status':None,'errno':None})
  ws=None
  try:
   ws=original(url,**kwargs)
   status=ws.getstatus()
   calls[0]['category']='HANDSHAKE_101' if ws.connected and status==101 else 'UNEXPECTED_HANDSHAKE'
   calls[0]['http_status']=status if type(status)is int and 100<=status<=599 else None
   return ws
  except Exception as ex:
   calls[0]=d.classify(ex,w)
   if ws is not None:
    try:ws.shutdown()
    except Exception:pass
   raise
 return once
def configure(d,n,r,c,mods,cfg,st):
 p,t,s,j,b,m=mods
 guard_r=n.fixed() # distinct unmodified fixed module, never mutate its R/auth/config
 r.R=R;r.auth=lambda current:expected(d,current)
 def bound_config(require_bound=True):
  result=terminal_check(d,n,guard_r,c,mods,cfg,st)
  j.R=R
  return result
 r.config=bound_config
def main():
 d,n,r,c,mods,cfg,st=fixed()
 p,t,s,j,b,m=mods
 c.safe_dir(R)
 need(not any((R/f).exists() or (R/f).is_symlink() for f in ('attempt.json','reconnect-technical.json','service.writerlock','epochs','lanes','binding.private.json','metadata.private.json')))
 if sys.argv[1:]==['preflight']:
  with ExitStack() as stack:
   n.locked(FIRST/'service.writerlock',stack)
   d.locked_preflight(n,r,c,mods,cfg,st,stack)
  print(json.dumps({'status':'PASS_FRESH_RECONNECT_PREFLIGHT_ONLY','lanes':30,'fences':33,'environment_keys_equal':10,'market_requests':0,'market_values_output':0}));return 0
 need(sys.argv[1:]==['run'] and c.private(R/'start-authorized.json')==expected(d,c))
 with ExitStack() as stack:
  n.locked(n.OLD/'service.writerlock',stack);n.locked(d.PREV/'service.writerlock',stack)
  n.locked(FIRST/'service.writerlock',stack)
  n.locked(R/'service.writerlock',stack,False)
  terminal_check(d,n,r,c,mods,cfg,st)
  # Verify all released using existing-only locks, then hand reacquisition to unchanged R2.
  with ExitStack() as lane_stack:
   for q in cfg['symbols']:n.locked(p.ROOT/'source-fences'/(q+'.lock'),lane_stack)
  c.save(R/'attempt.json',{'scope':'ONE_FRESH_SAME_COHORT_RECONNECT','attempts_reserved':1,'retries':0,'directory_gets':0})
  calls=[];original=t.connect;t.connect=wrap_connect(d,t,p.websocket,original,calls)
  configure(d,n,r,c,mods,cfg,st)
  # R2 emits only safe technical summaries, but suppress anything else.
  logging.disable(logging.CRITICAL)
  try:
   with open(os.devnull,'w') as sink,redirect_stdout(sink),redirect_stderr(sink):
    rc=r._run_locked()
  except Exception:rc=78
  finally:t.connect=original
  # A normal R2 rotation is terminal for this manually launched one-shot process.
  out={'status':'ONE_FRESH_BOUNDED_SAME_COHORT_SOURCE_ONLY','r2_exit':rc,'restart':False,'directory_gets':0,'logical_connection_calls':len(calls),'connect':calls[0] if calls else None,'market_values_output':0,'real_orders':0}
  c.save(R/'reconnect-technical.json',out)
 print(json.dumps(out,sort_keys=True))
 return 0 if rc==75 else 78
if __name__=='__main__':
 os.umask(0o077);sys.dont_write_bytecode=True
 try:sys.exit(main())
 except Exception:print('HOLD_FRESH_RECONNECT_GUARD_OR_PERSISTENCE_NO_RETRY');sys.exit(78)

