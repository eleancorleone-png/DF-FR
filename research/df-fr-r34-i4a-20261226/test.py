import pathlib,subprocess,json,sys,sqlite3,hashlib
P=pathlib.Path(__file__).parent;db=P/'local.db'
def run(*args):
 return json.loads(subprocess.check_output([sys.executable,str(P/'control.py'),*map(str,args)],text=True))
records=[]
def check(cid,op,rev,decision,cursor,state):
 r=run('command',db,cid,op,rev);assert r['decision']==decision and r['current']['cursor']==cursor and r['current']['state']==state;r['cmd']=cid;records.append(r)
assert run('init',db)['cursor']==0
check('1','tick',0,'PROCESSED',1,'RUNNING')
check('2','pause',1,'PAUSED',1,'PAUSED')
check('3','tick',2,'REJECT_TRANSITION',1,'PAUSED')
check('2','pause',1,'RETRY_NO_EFFECT',1,'PAUSED')
check('2','resume',2,'CONFLICT',1,'PAUSED')
check('4','resume',1,'STALE',1,'PAUSED')
check('5','resume',2,'RESUMED',1,'RUNNING')
check('6','tick',3,'PROCESSED',2,'RUNNING')
check('7','stop',4,'STOPPED',2,'STOPPED')
check('8','tick',5,'REJECT_TRANSITION',2,'STOPPED')
check('9','resume',5,'REJECT_TRANSITION',2,'STOPPED')
check('10','order',5,'REJECT_TRANSITION',2,'STOPPED')
projection=run('project',db,P/'index.html')
assert len(set(projection)-{'sources'})==7
(P/'projection.json').write_text(json.dumps(projection,sort_keys=True,ensure_ascii=False)+'\n')
with sqlite3.connect(f'file:{db}?mode=ro',uri=True) as conn:
 assert conn.execute('pragma integrity_check').fetchone()==('ok',)
 effects=conn.execute('select i from effects order by i').fetchall()
 assert effects==[(0,),(1,)]
 print(json.dumps({'status':'PASS_SCOPED_LOCAL_CONTROL_AND_7_DOMAIN_PROJECTION','records':records,'effects':len(effects),'separate_process_calls':14,'browser':'NOT_RUN','actual_owner_access':'NOT_RUN','formal_M11':'HOLD'},sort_keys=True))
