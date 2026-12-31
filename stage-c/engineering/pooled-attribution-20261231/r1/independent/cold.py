import pathlib,zipfile,hashlib,runpy,sys,subprocess,os,json,sqlite3,concurrent.futures,shutil
P=pathlib.Path('/mnt/d/Backup/Documents/ChatGPT/DF-FR-NodeProbe/2026-12-31')
D=pathlib.Path('/home/northstarlab/df-fr-c-attribution-r1-independent-20261231-private')
D.mkdir(exist_ok=False)
base=D/'scratch';base.mkdir()
oldzip=P/'df-fr-stage-c-attribution/outputs/df-fr-pool-attribution-source.zip'
newzip=P/'df-fr-stage-c-attribution/outputs/r1/df-fr-pool-attribution-r1-source.zip'
portable=P/'df-fr-stage-c-attribution/outputs/r1/df-fr-pool-attribution-r1-offline.zip'
fixture=P/'df-fr-stage-c-attribution-cold/outputs/df-fr-pool-attribution-cold-test.py'
prior=P/'df-fr-stage-c-attribution-cold/outputs/df-fr-pool-attribution-cold-receipt.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
pins={str(x):sha(x) for x in (oldzip,newzip,portable,fixture,prior)}
assert pins[str(fixture)]=='c8441cfd1f425597d22fd48cec0a33b800cf2ff9f82fbad114f6c3009e72e106'
for z,p in ((oldzip,D/'old'),(newzip,D/'new')):
 with zipfile.ZipFile(z) as a:
  assert a.testzip() is None and all(x.startswith('candidate/') or x=='source-manifest.json' for x in a.namelist())
  a.extractall(p)
old=D/'old/candidate';new=D/'new/candidate'
with zipfile.ZipFile(portable) as a:
 assert a.testzip() is None and all((new/x).read_bytes()==a.read(x) for x in a.namelist())
for f in ('pool_attribution.py','df_fr_c/ledger_mock.py','df_fr_c/ledger_oracle.py','provider_port.py','spot_offline.py','instrument_preflight.py'):
 assert sha(old/f)==sha(new/f)
cold=runpy.run_path(str(fixture))
g=cold['Case'].guest.__globals__
g['GUARD']=g['GUARD'].replace('runtime = pathlib.Path(sys.executable).resolve().parent','runtime = pathlib.Path("/usr")')
# entry point run_path directory with -I, source in independent D-backed WSL
C=cold['Case'];cfg=cold['config'];t=cold['targets'];owns=cold['OWNERS']
out={}
oldcase=C(base,old,'old-pause')
oldr=cold['unsent_switch'](oldcase)
assert oldr['final']['reserved_cash']==52 and oldr['final']['pending_prepared']
newcase=C(base,new,'new-pause');newcase.root.mkdir()
shutil.copyfile(oldcase.root/'mock.sqlite',newcase.root/'mock.sqlite')
oldhash=sha(oldcase.root/'mock.sqlite')
st=newcase.call('recover'); assert st==oldr['final']
iid={'intent_id':st['pending']}
before=newcase.read()
newcase.unchanged('abandon_unsent',iid,rc=72,fault='precommit')
newcase.call('abandon_unsent',iid,rc=71,fault='postcommit')
r=newcase.call('recover'); assert r['reserved_cash']==0 and r['paused'] and r['pending'] is None
after=newcase.read()
assert after['facts'][:-1]==before['facts'] and all(after[k]==before[k] for k in ('events','postings','balances'))
assert json.loads(after['facts'][-1][2])['data']['reason']=='PREPARED_NEVER_ATTEMPTED_LOCAL_ONLY'
assert newcase.unchanged('abandon_unsent',iid,rc=0)==r
newcase.unchanged('send',iid);assert sha(oldcase.root/'mock.sqlite')==oldhash
out['old_pause_release']={'old':52,'new':0,'calls':len(oldcase.calls)+len(newcase.calls)}
for action in ('send','cancel_send'):
 c=C(base,new,'unknown-'+action);c.open(cfg());i=c.admit(t(1,1,1,1),2,[(owns[0],1),(owns[2],1)])
 q=c.prepare(i,1000,0)
 if action=='cancel_send':
  c.call('send',q);c.call('recover_provider',q);c.call('cancel_request',q)
 c.unchanged(action,q,rc=72,fault='precommit')
 c.call(action,q,rc=71,fault='postcommit')
 c.call('pause');c.unchanged('abandon_unsent',q)
 rr=c.unchanged(action,q,rc=0);assert 'NO_RESEND' in rr[('provider_status' if action=='send' else 'cancel_provider_status')]
 assert c.call('recover')['reserved_cash']==52
 out[action]={'reserved':52,'calls':len(c.calls)}
for label in ('economics','trade_conflict','missing_receipt'):
 c=C(base,new,label); z=cold[label](c);out[label]={'calls':len(c.calls),'final':{k:z['final'][k] for k in ('cash','holding','fees','reserved_cash')}}
# Race with two separate CLI processes guarded under same lock.
for n in range(4):
 c=C(base,new,'race'+str(n));c.open(cfg());i=c.admit(t(1,1,1,1),2,[(owns[0],1),(owns[2],1)]);q=c.prepare(i,1000,0)
 args=lambda a:[str(c.root),a,'--json',cold['canonical'](q)]
 with concurrent.futures.ThreadPoolExecutor(2) as pool:
  aa=pool.submit(c.guest,'cli',args('send'));bb=pool.submit(c.guest,'cli',args('abandon_unsent'))
  a,b=aa.result(),bb.result()
 assert sorted([a.returncode,b.returncode])==[0,2],(a.returncode,b.returncode,a.stderr,b.stderr)
 rr=c.call('recover'); facts=[json.loads(x[2])['kind'] for x in c.read()['facts']]
 assert ('send_attempt' in facts) != ('local_abandon' in facts)
 assert rr['reserved_cash']==(52 if 'send_attempt' in facts else 0)
 out['race'+str(n)]={'sent':'send_attempt' in facts,'calls':len(c.calls)+2}
# Fresh source build exact portable, exclusively published.
build=D/'new-built.zip'
for expected in (0,1):
 proc=subprocess.run([sys.executable,'-I','-B',str(new/'build_portable.py'),str(build)],capture_output=True)
 assert proc.returncode==expected,(proc.returncode,proc.stderr)
assert sha(build)==sha(portable)
out['build']={'sha256':sha(build)}
assert all(sha(pathlib.Path(p))==h for p,h in pins.items())
(D/'receipt.json').write_text(json.dumps({'status':'GO_SCOPED_SYNTHETIC','checks':out,'pins':pins,'actual_qualification':'NOT_RUN','real_orders':0},indent=2))
print(json.dumps(out))
