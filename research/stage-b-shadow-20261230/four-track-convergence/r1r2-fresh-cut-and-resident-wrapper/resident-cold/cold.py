'''Independent isolated synthetic wrapper cold check. No actual source or unit.'''
import hashlib,importlib.util,json,os,re,sys,time,subprocess,types
from pathlib import Path
os.umask(0o077)
r=Path(__file__).resolve().parent
base=r.parent/'df-fr-resident-observer-wrapper-20261230-synthetic'
pins={'wrapper.py':'c97087a4bab038c91534cf7330030ede9abb73d16bd33ecd202e334cb4e54a7a','fixture.py':'ca8dfb92220ef97834b8895215180efde84793d604e50eb6323fc41095ee43c1','test.py':'762713f804afe71066b3773afaf85ece25d4e05464c90a354acf1cdab7a346ee','technical.json':'a9bc045fde0cd53ee3bfadc8a28c492ea65b002861f453e52d9647d7b1f85e0b'}
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=[]
def ck(name,v):
 assert v,name
 checks.append(name)
def reject(name,f):
 try:f()
 except (RuntimeError,FileExistsError):ck(name,True)
 else:raise AssertionError(name)
for k,v in pins.items():ck('pin_'+k,h(base/k)==v)
sp=importlib.util.spec_from_file_location('w',base/'wrapper.py');w=importlib.util.module_from_spec(sp);sp.loader.exec_module(w)
c=r/'fixture.py';c.write_bytes((base/'fixture.py').read_bytes())
d=r/'signal';d.mkdir(mode=0o700)
p=d/'manifest.json'
a={'kind':'SYNTHETIC','unit':'df-fr-resident-observer-r1r2-independent-signal','candidate':str(c),'pins':{str(c):h(c)},'runtime_s':2,'fixture_mode':'signal','wrapper_sha256':h(base/'wrapper.py')}
p.write_text(json.dumps(a))
valid,rr,cc=w.load(str(p),h(p))
ck('manifest_exact_bound',(rr,cc)==(d,c))
reject('wrong_manifest_hash',lambda:w.load(str(p),'0'*64))
# Mutated candidate fails actual pre gate without launching.
c.write_text('changed fixture');reject('mutated_candidate_hash',lambda:w.pre(valid,cc));c.write_bytes((base/'fixture.py').read_bytes())
ck('pin_after_restore',h(c)==a['pins'][str(c)])
# Check exact launch envelope through mock to avoid actual unit changes.
fake=r/'mock';fake.mkdir(mode=0o700);mp=fake/'manifest.json';mp.write_text(json.dumps(a));aa,dd,ccc=w.load(str(mp),h(mp))
calls=[];oldrun=w.subprocess.run
def run(cmd,**kw):
 calls.append((cmd,kw));return types.SimpleNamespace(returncode=0)
w.subprocess.run=run
try:w.launch(aa,dd,ccc,str(mp),h(mp))
finally:w.subprocess.run=oldrun
cmd,kw=calls[0]
ck('launch_user_collect',cmd[:5]==['systemd-run','--user','--quiet','--collect','--unit='+a['unit']])
ck('not_attached_to_wait_or_pipe',not any(x in cmd for x in ('--wait','--pipe','--pty')) and kw['stdin']==subprocess.DEVNULL and kw['stdout']==subprocess.DEVNULL)
ck('runtime_and_stop_bounded','--property=RuntimeMaxSec=2s' in cmd and '--property=TimeoutStopSec=2s' in cmd and kw['timeout']==20)
ck('single_attempt_scope','--property=Restart=no' in cmd and '--property=KillMode=control-group' in cmd)
ck('stop_post_pinned_manifest_argument',any(x.startswith('--property=ExecStopPost=') and x.endswith(' finish '+str(mp)+' '+h(mp)) for x in cmd))
ck('submitted_durable',(fake/'submitted.json').is_file() and (fake/'submission-return.json').is_file())
# Replay fails even if manager response exists and no started marker.
reject('duplicate_submission',lambda:w.launch(aa,dd,ccc,str(mp),h(mp)))
# Gate duplicate blocked without actual process, even before exec.
w.record(fake/'started.json',{'status':'STARTED_ONCE'})
reject('duplicate_gate',lambda:w.gate(aa,dd,ccc))
# Stop post receipt exact sanitized; a signal with success is NOT success semantics.
os.environ.update(SERVICE_RESULT='success',EXIT_CODE='killed',EXIT_STATUS='TERM')
w.finish(aa,dd,ccc)
out=json.loads((fake/'terminal.json').read_text())
ck('signal_success_raw_not_normal_exit',(out['service_result'],out['exit_code_kind'],out['exit_status'])==('success','killed','TERM'))
prior=h(fake/'terminal.json');reject('no_terminal_overwrite',lambda:w.finish(aa,dd,ccc));ck('terminal_unchanged',h(fake/'terminal.json')==prior)
# Invalid environment values do not escape receipt.
x=r/'unknown';x.mkdir(mode=0o700)
os.environ.update(SERVICE_RESULT='untrusted value',EXIT_CODE='nope',EXIT_STATUS='other')
w.finish(aa,x,ccc);z=json.loads((x/'terminal.json').read_text())
ck('unknown_exit_fields_sanitized',(z['service_result'],z['exit_code_kind'],z['exit_status'])==('UNKNOWN','UNKNOWN','UNKNOWN'))
# Actual candidate name/path and authorization existence: test only dummy shape,
# no actual authorization semantics presumed, candidate itself must self-auth.
act=r/'dummy-private';act.mkdir(mode=0o700);ac=act/'observer.py';ac.write_text('raise AssertionError("not executed")')
ap=r/'actual-shaped-manifest';ap.mkdir(mode=0o700);am=ap/'manifest.json';ai={**a,'kind':'ACTUAL_FUTURE','candidate':str(ac),'pins':{str(ac):h(ac)},'runtime_s':12090,'fixture_mode':None}
am.write_text(json.dumps(ai));x,_,y=w.load(str(am),h(am))
reject('actual_missing_authorization_blocks',lambda:w.pre(x,y))
(act/'authorization.json').write_text('{}')
(act/'native-run-private').mkdir(mode=0o700)
reject('actual_existing_run_blocks',lambda:w.pre(x,y))
source=json.loads((base/'technical.json').read_text())
ck('author_fixture_signal_success_verified',source['cases']['signal']['service_result']=='success' and source['cases']['signal']['exit_code_kind']=='killed')
ck('author_fixture_timeout_verified',source['cases']['timeout']['service_result']=='timeout')
res={'status':'GO_SCOPED_WRAPPER_STATIC_AND_ISOLATED_MOCKED_CONTROLS','checks':len(checks),'passed':checks,'actual_source_reads':0,'actual_runs':0,'new_units':0,'market_requests':0,'limitations':['trusted same-UID; no hostile same-UID filesystem race claim','manager/host failure can prevent stop-post; missing/malformed receipt is UNKNOWN','wrapper does not itself assert actual success; external cold requires started true, normal exit zero, service success, technical and final present, hold absent, independently validated candidate/runtime evidence','manifest pins only caller-listed files; complete actual candidate dependency and authorization verification remains required in exact candidate','no independent real systemd run; author fixed synthetic unit records only']}
with (r/'technical.json').open('x') as f:json.dump(res,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(res,sort_keys=True))
