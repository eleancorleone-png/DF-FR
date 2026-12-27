import sys,json,hashlib,subprocess,datetime,time,pathlib,argparse,sqlite3,shutil
parser=argparse.ArgumentParser()
parser.add_argument('--workspace',type=pathlib.Path,required=True)
parser.add_argument('--candidate',type=pathlib.Path,required=True)
parser.add_argument('--effect-python',type=pathlib.Path)
parser.add_argument('--corrupt-copy',type=pathlib.Path)
arg=parser.parse_args()
P=arg.workspace.resolve()
legacy=P/'stage-c-observed-status-20261227/mock_observation.py'
root=P/'stage-c-observed-status-20261227/fixed-root'
effect=P/'stage-c-execution-effect-profile-20261227/effect-private.sqlite'
normal=P/'stage-c-mock-20261227/c_mock_demo.sqlite'
unknown=P/'stage-c-mock-unknown-20261227/unknown-demo.sqlite'
bound=P/'stage-c-ledger-binding-20261227/bound-demo.sqlite'
py=arg.effect_python or P/'stage-c-mock-package-20261227/venv/bin/python'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs=[normal,unknown,bound,effect]
before={p.name:sha(p) for p in inputs}
assert before[effect.name]=='fea5aee7a6954ebe8b6ab123f0aebefb0a1b2698758e4505ae403c946ba2482d'
args=['--archive-root',str(root),'--fixed-execution',str(normal),'--fixed-unknown',str(unknown),'--bound-artificial-ledger',str(bound)]
source=arg.candidate.read_text()
records=[]
def call(label,cmd):
 r=subprocess.run(cmd,capture_output=True,text=True,timeout=45)
 val=json.loads(r.stdout)
 records.append({'label':label,'exit':r.returncode,'stdout_sha256':hashlib.sha256(r.stdout.encode()).hexdigest(),'result':val})
 return r,val
old,vold=call('legacy',[sys.executable,'-B',str(legacy),*args])
base=[sys.executable,'-B',str(arg.candidate.resolve()),'--legacy-observer',str(legacy),*args]
r,v=call('new-default',base)
assert r.returncode==old.returncode==0 and r.stdout==old.stdout
opts=lambda db,pin:['--effect-python',str(py),'--effect-db',str(db),'--effect-sha256',pin]
r1,v1=call('sample1',base+opts(effect,before[effect.name]))
time.sleep(.35)
r2,v2=call('sample2',base+opts(effect,before[effect.name]))
a=v1['partitions']['fixed_c0_effect'];b=v2['partitions']['fixed_c0_effect']
assert r1.returncode==r2.returncode==0 and a['observations']==b['observations'] and a['observer_read_at']<b['observer_read_at']
assert v1['partitions']|{} and all(v1['partitions'][k]==vold['partitions'][k] for k in vold['partitions'])
assert a['source_fact_time']==a['execution_state']=='UNKNOWN' and a['execution_authorized'] is False
assert tuple(a['observations'][k] for k in ('source_facts','ledger_events','posting_rows','cash_paper_ticks','holding_coupon_ticks','reserve_paper_ticks','fee_paper_ticks'))==(5,2,9,949,2,0,1)
for label,db,pin in [('wrong-app',bound,before[bound.name]),('missing',effect.with_name('absent-c2-fixture.sqlite'),before[effect.name]),('wrong-pin',effect,'0'*64)]:
 r,v=call(label,base+opts(db,pin))
 q=v['partitions']['fixed_c0_effect']
 assert r.returncode==2 and q['status']=='HOLD' and 'observations' not in q
corrupt_status='NOT_RUN_NO_COPY_OPTION'
if arg.corrupt_copy:
 dest=arg.corrupt_copy.resolve()
 assert not dest.exists() and dest.parent.is_dir()
 assert dest != effect.resolve()
 shutil.copyfile(effect,dest)
 with sqlite3.connect(dest) as conn:
  assert conn.execute("UPDATE source_facts SET payload_sha256=? WHERE seq=1",('0'*64,)).rowcount==1
 damaged=sha(dest)
 r,v=call('corrupt-isolated-copy',base+opts(dest,damaged))
 assert r.returncode==2 and v['partitions']['fixed_c0_effect']['status']=='HOLD'
 assert 'observations' not in v['partitions']['fixed_c0_effect'] and sha(dest)==damaged
 corrupt_status='REFUSED_SCOPED_AND_COPY_UNCHANGED'
ns={'__name__':'c2_observer'}
exec(source,ns)
t=datetime.datetime.fromisoformat(a['observer_read_at'])
assert ns['read_side'](a,t+datetime.timedelta(seconds=61))['status']=='HOLD'
assert ns['read_side'](a,t-datetime.timedelta(seconds=1))['status']=='HOLD'
assert ns['read_side'](a,t)['status']=='CONSISTENT_SCOPED'
after={p.name:sha(p) for p in inputs}
assert before==after
print(json.dumps({'status':'PASS_SCOPED_IN_MEMORY_SOURCE_WITH_EXISTING_INSTALLED_C0','calls':records,'db_hashes_before':before,'db_hashes_after':after,'stale_controls':'deterministic 3 passed','new_lifecycle_runs':0,'new_install':False,'corrupt_copy':corrupt_status,'new_funds':False,'real_orders':0,'external_dispatches':0},sort_keys=True))
