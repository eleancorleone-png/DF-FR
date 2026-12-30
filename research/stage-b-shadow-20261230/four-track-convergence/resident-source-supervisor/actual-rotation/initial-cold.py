import sys,subprocess
sys.path.insert(0,'/home/northstarlab/df-fr-resident-spot-convergence-r3r1-20261230-private');import supervised as q
assert q.sha(q.R/'supervised.py')=='32466edbef4389443d5fe13a756bb31e31f541322924c31d8499a9539ad6d782'
assert q.sha(q.UNIT)=='92bdd6789a567d60c3e618eb59fa7fe482521bfeedd7152f17bc1499007a2a18'
assert q.read(q.R/'authorized.json')==q.authority()
f,d,n,r,c,mods,old,pre,cfg=q.predecessor();p,t,s,j,b,m=mods
st=dict(x.split('=',1) for x in subprocess.check_output(['systemctl','--user','show',q.UNIT.name,'-p','ActiveState','-p','SubState','-p','MainPID','-p','NRestarts','-p','ExecMainStatus'],text=True).splitlines())
a=q.R/'attempt-001'
assert q.read(a/'reserved.json')=={'attempt':1,'scope':'ONE_FRESH_EPOCH_NO_SPLICE','one_connection':True,'boot':c.boot()}
assert q.read(a/'start-authorized.json')=={'scope':'FRESH_AUTHORIZED_GENERATION','attempt':1,'authority_private_sha256':q.sha(q.R/'authorized.json')}
assert q.read(a/'epochs'/'epoch-001'/'attempt.json')=={'epoch':1,'attempts_reserved':1,'no_retry_in_process':True}
j.R=a;url=c.WS+'/'.join(x.lower()+'@kline_1m' for x in cfg['symbols']);vals=[]
for i,x in enumerate(cfg['symbols']):
 lane='lane-%03d'%i;db=a/'lanes'/lane/'live.sqlite';prior=q.F/'lanes'/lane/'live.sqlite'
 assert db.is_file() and not db.samefile(prior)
 vals.append(j.status(db,source=url+'#lane='+x))
print('SERVICE',st,'LANES',len(vals),'INTEGRITY',sum(v['sqlite_integrity_pass'] for v in vals),'MATCHED_WITNESSES',sum(v['closed_unique_records']==v['persisted_commit_witnesses'] for v in vals),'WITNESSES',sum(v['persisted_commit_witnesses'] for v in vals),'LANES_WITNESSED',sum(v['persisted_commit_witnesses']>0 for v in vals),'ACTIVE',sum(v['active_sessions'] for v in vals),'HOLD',sum(v['hold_segments'] for v in vals),'LEASE_COUNT',len(list(q.R.glob('lease-*'))),'TERMINAL',(a/'terminal.json').exists())

