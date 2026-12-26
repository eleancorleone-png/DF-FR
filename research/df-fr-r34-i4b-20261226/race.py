import pathlib,subprocess,json,sys,sqlite3
P=pathlib.Path(__file__).parent
def cmd(*args):
 return [sys.executable,str(P/'control.py'),*map(str,args)]
def run(*args):
 return json.loads(subprocess.check_output(cmd(*args),text=True))
def pair(db,a,b):
 jobs=[subprocess.Popen(cmd('command',db,*request),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for request in (a,b)]
 out=[]
 for j in jobs:
  so,se=j.communicate(timeout=15)
  assert j.returncode==0 and not se
  out.append(json.loads(so))
 return out
records=[]
for trial in range(8):
 db=P/f'race-{trial}.db';run('init',db)
 # Same expected revision: pause and tick race. Exactly one can change state.
 a,b=pair(db,('p','pause',0),('t','tick',0));s=run('status',db)
 assert sorted([a['decision'],b['decision']]) in (['PAUSED','STALE'],['PROCESSED','STALE'])
 assert s['revision']==1 and s['cursor'] in (0,1)
 if s['state']=='PAUSED':
  assert s['cursor']==0
 else:assert s['state']=='RUNNING' and s['cursor']==1
 # Model response loss: actual control executes in a new process, stdout discarded.
 cid='lost-stop';res=subprocess.run(cmd('command',db,cid,'stop',1),stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=15)
 assert res.returncode==0 and not res.stderr
 s2=run('status',db);assert s2['state']=='STOPPED' and s2['revision']==2 and s2['cursor']==s['cursor']
 retry=run('command',db,cid,'stop',1)
 assert retry['decision']=='RETRY_NO_EFFECT' and retry['original']['decision']=='STOPPED' and retry['current']==s2
 invalid=run('command',db,'late','tick',2)
 assert invalid['decision']=='REJECT_TRANSITION' and invalid['current']==s2
 with sqlite3.connect(f'file:{db}?mode=ro',uri=True) as c:
  assert c.execute('pragma integrity_check').fetchone()==('ok',)
  effects=c.execute('select count(*) from effects').fetchone()[0];assert effects==s2['cursor']
  assert c.execute('select count(*) from commands').fetchone()==(4,)
 records.append({'trial':trial,'race_decisions':[a['decision'],b['decision']],'state_after_race':s,'response_discarded_then_retry':retry['decision'],'final':s2,'effects':effects})
print(json.dumps({'status':'PASS_SCOPED_SQLITE_RACE_AND_RESPONSE_LOSS','actual_races':len(records),'records':records,'no_real_orders':True,'scope':'synthetic local controls, not browser/public authorization'},sort_keys=True))
