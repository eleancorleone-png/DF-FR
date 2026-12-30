import sys,time,stat,errno,shutil
from contextlib import ExitStack
sys.path.insert(0,'/home/northstarlab/df-fr-resident-spot-convergence-r3r1-20261230-private');import supervised as q
stage='pins'
try:
 assert q.sha(q.R/'supervised.py')=='32466edbef4389443d5fe13a756bb31e31f541322924c31d8499a9539ad6d782'
 assert q.sha(q.UNIT)=='92bdd6789a567d60c3e618eb59fa7fe482521bfeedd7152f17bc1499007a2a18'
 assert q.sha(q.R/'delta-controls.py')=='2f4f837d48c063d08ceed84e15b3d0a1d3d7842725789e61bfbc1a64dbdece56'
 assert 'Restart=no' in q.UNIT.read_text() and 'RestartForceExitStatus=75' in q.UNIT.read_text() and 'RestartPreventExitStatus=78' in q.UNIT.read_text()
 stage='predecessor_and_census'
 f,d,n,r,c,mods,old,pre,cfg=q.predecessor();p,t,s,j,b,m=mods
 assert not any((q.R/z).exists() or (q.R/z).is_symlink() for z in ('authorized.json','service.writerlock','attempt-001','lease-001'))
 with ExitStack() as stack:
  for path in (n.OLD,d.PREV,f.FIRST,q.F):q.lock(path/'service.writerlock',stack,True)
  for x in cfg['symbols']:q.lock(p.ROOT/'source-fences'/(x+'.lock'),stack,True)
  assert n.current_config(r,c,mods,old,pre)[2]==cfg
  q.census(n,r,c,p,old,pre,cfg)
  proof=q.verify_closed_predecessors(j,cfg,c,p,n,d)
  q.verify_prior(q.R,cfg,c,p,n,j,t,'UNUSED_EMPTY_GENERATION_LEDGER')
  assert q.attempts(q.R,c.boot(),time.monotonic_ns(),time.time_ns())==(1,0,0)
  lease_seconds=r.remaining(c,cfg)/1e9
  assert lease_seconds>=2*(r.LIMIT+r.EPOCH_MARGIN)
  assert q.metadata_lease(c,n,r,m,s,p,cfg,d.PREV/'metadata.private.json')==cfg
  assert not (q.R/'lease-001').exists()
  assert q.read(q.R/'baseline.private.json')=={'scope':'SAME_COHORT_BOUND','boot':c.boot(),'prior_fresh_terminal_private_sha256':q.sha(q.F/'reconnect-technical.json'),'prior_config_private_sha256':q.sha(d.PREV/'binding.private.json'),'prior_metadata_private_sha256':q.sha(d.PREV/'metadata.private.json'),'source_code_sha256':q.sha(q.R/'supervised.py'),'unit_sha256':q.sha(q.UNIT)}
 stage='guard_controls'
 good={'category':'HANDSHAKE_101','exception_class':None,'http_status':101,'errno':None}
 tech={'status':'NORMAL_ROTATION','restart_allowed':True,'attempts':1,'handshake_101':1,'frames':993}
 assert q.result(tech,good,proof,None,75)=='NORMAL'
 assert q.result(tech,good,dict(proof,verified=False),None,75)=='HOLD'
 assert q.result(tech,dict(good,exception_class='OTHER'),proof,None,75)=='HOLD'
 assert q.result(tech,good,proof,'TRANSPORT_RESET',75)=='HOLD'
 tr=dict(tech,status='TRANSIENT_RECEIVE')
 assert q.result(tr,good,proof,None,75)=='HOLD'
 assert q.result(tr,good,proof,'TRANSPORT_TIMEOUT',75)=='TRANSIENT'
 assert not q.classify_retry({'category':'SOCKET_CONNECT','exception_class':'ConnectionRefusedError','http_status':None,'errno':errno.ECONNRESET})
 assert q.classify_retry({'category':'SOCKET_CONNECT','exception_class':'ConnectionRefusedError','http_status':None,'errno':errno.ECONNREFUSED})
 assert shutil.disk_usage('/mnt/d').free>=q.MIN_D_FREE
 print('FINAL_COLD_GO_CANDIDATE_LOCAL_ONLY','PINS',3,'PRIOR_LANES',60,'PRIOR_WITNESSES',480,'OLDER',n.old_guard(r,c,mods,old),'PRIOR_CENSUS_PIN_COUNT',len(cfg['source_identity_pins_private']),'FENCES',34,'LEASE_REMAINING_SECONDS',int(lease_seconds),'CONTROL_ASSERTIONS',8,'NO_NEW_REQUEST',True,'NO_AUTH_OR_ACTIVE',True)
except Exception as e:print('HOLD_STAGE',stage,'TYPE',type(e).__name__);sys.exit(1)

