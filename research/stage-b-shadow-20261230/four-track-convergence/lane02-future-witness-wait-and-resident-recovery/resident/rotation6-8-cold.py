"""Local read-only validation of completed resident generations and lease; never requests or locks."""
import sys,subprocess,time
from pathlib import Path
R=Path.home()/'df-fr-resident-spot-convergence-r3r1-20261230-private';sys.path.insert(0,str(R))
import supervised as q
stage='pins'
try:
 assert q.sha(q.R/'supervised.py')=='32466edbef4389443d5fe13a756bb31e31f541322924c31d8499a9539ad6d782'
 assert q.sha(q.UNIT)=='92bdd6789a567d60c3e618eb59fa7fe482521bfeedd7152f17bc1499007a2a18'
 assert q.read(q.R/'authorized.json')==q.authority()
 f,d,n,r,c,mods,old,pre,cfg=q.predecessor();p,t,s,j,b,m=mods
 st=dict(x.split('=',1) for x in subprocess.check_output(['systemctl','--user','show',q.UNIT.name,'-p','ActiveState','-p','SubState','-p','MainPID','-p','NRestarts','-p','ExecMainStatus'],text=True).splitlines())
 stage='lease'
 dirs=sorted(R.glob('lease-*'));assert [x.name for x in dirs]==['lease-%03d'%i for i in range(1,len(dirs)+1)] and len(dirs)<=q.MAX_RENEWALS
 original=n.strict_rows(c,s,p,m.parse(q.private_raw(d.PREV/'metadata.private.json')),cfg['symbols'])
 cm,cw=cfg['metadata_received_mono'],cfg['metadata_received_wall']
 for i,l in enumerate(dirs,1):
  a=q.read(l/'reserved.json');z=q.read(l/'terminal.json')
  assert a=={'lease':i,'one_directory_get':True,'boot':c.boot()} and set(z)=={'lease','boot','result','mono','wall','metadata_private_sha256'} and z['lease']==i and z['boot']==c.boot() and z['result']=='PASS'
  assert z['metadata_private_sha256']==q.sha(l/'catalog.private.json') and type(z['mono']) is type(z['wall']) is int and cm<z['mono']<=time.monotonic_ns() and cw<=z['wall']<=time.time_ns()
  assert n.strict_rows(c,s,p,m.parse(q.private_raw(l/'catalog.private.json')),cfg['symbols'])==original
  cm,cw=z['mono'],z['wall']
 stage='generation_technical_and_db'
 dirs2=sorted(R.glob('attempt-*'));assert [x.name for x in dirs2]==['attempt-%03d'%i for i in range(1,len(dirs2)+1)]
 out=[];url=c.WS+'/'.join(x.lower()+'@kline_1m' for x in cfg['symbols'])
 for i,a in enumerate(dirs2,1):
  if i<6:continue # earlier terminal generations independently verified
  assert q.read(a/'reserved.json')=={'attempt':i,'scope':'ONE_FRESH_EPOCH_NO_SPLICE','one_connection':True,'boot':c.boot()}
  assert q.read(a/'start-authorized.json')=={'scope':'FRESH_AUTHORIZED_GENERATION','attempt':i,'authority_private_sha256':q.sha(R/'authorized.json')}
  assert q.read(a/'epochs'/'epoch-001'/'attempt.json')=={'epoch':1,'attempts_reserved':1,'no_retry_in_process':True}
  j.R=a;vals=[]
  for k,x in enumerate(cfg['symbols']):
   lane='lane-%03d'%k;db=a/'lanes'/lane/'live.sqlite';prior=q.F/'lanes'/lane/'live.sqlite'
   assert db.is_file() and not db.samefile(prior)
   vals.append(j.status(db,source=url+'#lane='+x))
  witness=sum(v['persisted_commit_witnesses'] for v in vals)
  proof={'verified':True,'lanes':len(vals),'sessions':sum(v['sessions'] for v in vals),'witnesses':witness,'each_witness':all(v['persisted_commit_witnesses']>0 for v in vals),'blocked':sum(v['hold_segments'] for v in vals)}
  assert all(v['sqlite_integrity_pass'] and v['closed_unique_records']==v['persisted_commit_witnesses'] for v in vals)
  if (a/'terminal.json').exists():
   term=q.read(a/'terminal.json');tech=q.read(a/'epochs'/'epoch-001'/'technical.json');end=q.read(a/'epochs'/'epoch-001'/'terminal.private.json')
   assert term['proof']==proof and term['technical']==q.summary(tech) and term['outcome']==q.result(q.summary(tech),term['connect'],proof,q.receive_category(a/'epochs'/'epoch-001'/'transport-failures-technical.jsonl',t),term['rc'])
   assert term['outcome'] in ('NORMAL','TRANSIENT') and end=={'epoch':1,'restart':'ALLOW_CONTROLLED_75','all_witnessed':True,'blocked':[],'cumulative_witnesses':witness,'reason':tech['status']}
   assert all(v['sessions']==1 and v['active_sessions']==v['hold_segments']==v['interrupted_segments']==0 for v in vals)
   for k,x in enumerate(cfg['symbols']):
    with j.opened(a/'lanes'/('lane-%03d'%k)/'live.sqlite','ro',source=url+'#lane='+x) as db:assert db.execute('SELECT generation,state FROM sessions').fetchall()==[(1,'CLOSED')]
   out.append({'attempt':i,'status':term['outcome'],'receive_category':term['receive_category'],'lanes':len(vals),'witnesses':witness,'active':0,'holds':0})
  else:
   assert i==len(dirs2)
   out.append({'attempt':i,'status':'ACTIVE_OR_PENDING','lanes':len(vals),'witnesses':witness,'active':sum(v['active_sessions'] for v in vals),'holds':sum(v['hold_segments'] for v in vals)})
 print({'status':'PASS_LOCAL_RESIDENT_TECHNICAL_ONLY','current_service':{k:st[k] for k in ('ActiveState','SubState','NRestarts','ExecMainStatus')},'verified_lease_count':len(dirs),'verified_lease_cohort_count':len(original),'generations':out,'new_requests':0,'private_values_output':0,'locks_accessed':0,'cross_generation_continuity':'NOT_CLAIMED'})
except Exception as e:print('HOLD_STAGE',stage,'TYPE',type(e).__name__);sys.exit(1)

