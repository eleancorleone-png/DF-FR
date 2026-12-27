"""Run exactly two real installed observations and independent local consumers."""
import argparse,copy,hashlib,json,os,sqlite3,subprocess,sys,time
from pathlib import Path
import c_profile as c
import sync_contract as sync
p=argparse.ArgumentParser();p.add_argument('--workspace',required=True,type=Path);a=p.parse_args()
W=a.workspace.resolve();D=Path(__file__).resolve().parent;db=D/'receiver.sqlite'
assert not db.exists()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=[W/'stage-c-mock-20261227/c_mock_demo.sqlite',W/'stage-c-mock-unknown-20261227/unknown-demo.sqlite',W/'stage-c-ledger-binding-20261227/bound-demo.sqlite',W/'stage-c-execution-effect-profile-20261227/effect-private.sqlite']
before={p.name:sha(p) for p in old}
assert before=={'c_mock_demo.sqlite':'64b6be71dab02f57fd0bc10495f69c5ed1e152286cfb94d53f7075da5cdce5a4','unknown-demo.sqlite':'e5a424b09b7bc818d66c148d1304f2da614a0dbe2c589e115e8483e3b0791158','bound-demo.sqlite':'0cdd2247aca502ec8c262d521304e9f322d96a38484e32fa7fbcf67242f8c0ee','effect-private.sqlite':'fea5aee7a6954ebe8b6ab123f0aebefb0a1b2698758e4505ae403c946ba2482d'}
calls=[];control=[]
def read(label,path=db,disconnect=False):
    r=subprocess.run(['node',str(D/'consume.mjs'),str(path)]+(['--disconnect'] if disconnect else []),capture_output=True,timeout=20)
    assert r.returncode==0
    v=json.loads(r.stdout);calls.append({'label':label,'exit':r.returncode,'result':v,'stdout_sha256':hashlib.sha256(r.stdout).hexdigest()});return v
def check(label,ok):
    assert ok,label
    control.append(label)
missing=D/'absent-receiver.sqlite';check('missing not created',read('missing',missing)['rows']==[] and not missing.exists())
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
proc=subprocess.Popen([sys.executable,'-B',str(D/'receiver.py'),'produce',str(W),str(db)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)
lines=[];views=[]
for i in (1,2):
    ln=proc.stdout.readline();v=json.loads(ln);lines.append(v)
    check('actual producer sample '+str(i),v['status']=='RECORDED_READ_ONLY' and v['revision']==i)
    x=read('independent_consumer_'+str(i));views.append(x)
    check('actual independent view '+str(i),x['status']=='RECENT_C_OBSERVATION_NOT_LIVE' and x['revision']==i and len(x['rows'])==17 and x['source_fact_time']==x['source_currentness']==x['observer_process_alive']=='UNKNOWN' and x['execution_authorized'] is False)
check('producer exits no extra sample',proc.wait(timeout=20)==0 and not proc.stdout.read().strip())
check('same source different actual sample',lines[0]['source_snapshot_sha256']==lines[1]['source_snapshot_sha256']==c.REPORT_PIN and lines[0]['projection_sha256']!=lines[1]['projection_sha256'] and lines[0]['observer_read_at']<lines[1]['observer_read_at'] and views[0]['rows']==views[1]['rows'])
check('actual three clocks',all(v['observer_read_ms']<=v['received_ms']<=v['displayed_ms'] for v in views))
h=sha(db)
with sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True) as d:
    d.execute('PRAGMA query_only=ON');records=[json.loads(r[0]) for r in d.execute('SELECT envelope FROM display_snapshots ORDER BY revision')]
check('only two existing receiver tables',len(records)==2)
with sqlite3.connect(db) as d:
    check('exact replay no refresh',sync.put(d,records[1],time.time_ns()//1_000_000)=='ALREADY_RECORDED')
    conflict=copy.deepcopy(records[0]);conflict['revision']=2
    check('same revision conflict',sync.put(d,conflict,time.time_ns()//1_000_000)=='VERSION_CONFLICT_NO_CHANGE')
    wrong=copy.deepcopy(records[1]);wrong['source_pin']='0'*64
    try:sync.put(d,wrong,time.time_ns()//1_000_000)
    except ValueError:control.append('wrong source refused')
    else:raise AssertionError('wrong source accepted')
check('replay and conflicts bytes unchanged',sha(db)==h)
x=read('reopen');check('reopen preserves latest original times and rows',x['revision']==2 and all(x[k]==views[1][k] for k in ('observer_read_ms','received_ms','source_snapshot_sha256','rows')))
check('disconnect clears',read('disconnect',disconnect=True)['reason']=='DISCONNECTED' and calls[-1]['result']['rows']==[])
check('reconnect non-current',read('reconnect')['status']=='RECENT_C_OBSERVATION_NOT_LIVE')
# Wrong-lineage independent, synthetic empty receiver; no original DB or source mutation.
foreign=D/'foreign-receiver.sqlite';assert not foreign.exists()
with sqlite3.connect(foreign) as d:sync.initialize(d,'0'*64,1,c.ORIGIN)
check('wrong lineage clears',read('wrong_lineage',foreign)['reason']=='LINEAGE_UNKNOWN')
check('real elapsed ttl before wait',time.time_ns()//1_000_000-views[1]['observer_read_ms']<sync.TTL_MS)
deadline=views[1]['observer_read_ms']+sync.TTL_MS+500
time.sleep(max(0,(deadline-time.time_ns()//1_000_000)/1000))
check('real elapsed ttl clears rows',read('expired')['reason']=='EXPIRED' and not calls[-1]['result']['rows'])
check('all readonly consumer and stale read unchanged',sha(db)==h)
after={p.name:sha(p) for p in old};check('original closed db unchanged',before==after)
with sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True) as d:
    tables=[r[0] for r in d.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    check('existing two receiver tables unchanged',tables==['display_binding','display_snapshots'])
print(json.dumps({'status':'PASS_SCOPED_ACTUAL_TWO_CLOSED_OBSERVER_SAMPLES','source_snapshot_sha256':c.REPORT_PIN,'actual_producer_samples':lines,'independent_consumer_calls':calls,'checks':control,'receiver_sha256':h,'four_original_db_hashes_before':before,'four_original_db_hashes_after':after,'receiver_tables':tables,'ttl_ms':sync.TTL_MS,'fresh_source_fact_time':'UNKNOWN','new_lifecycle_runs':0,'real_orders':0,'real_funds':False,'no_site_or_service':True},sort_keys=True,indent=2))
