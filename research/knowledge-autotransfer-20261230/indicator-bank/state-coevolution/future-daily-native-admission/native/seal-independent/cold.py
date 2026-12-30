import sys,json,hashlib,importlib.util,shutil,ast
from pathlib import Path
A=Path('/home/northstarlab/df-fr-daily-native-admission-20261230-private');R=Path(__file__).resolve().parent
sys.path.insert(0,str(A));import supervisor_gate as g
pins={'supervisor_gate.py':'513c0cbf7479f8a42b0c596642cf2d2eae4e4407d7a2e4b97b3eddc2dd9ba78f','supervisor-gate-controls.py':'2abaef31a5938ea311c3a956a3d0f772c54aa800a9e5f919c6eba86d9885249b','supervisor-gate-technical.json':'feadc06c4ae67ceeb7dcf9b974449960b128407c28878de742098c6fc9625187','build-actual-r4r1-r1.py':'54fa8571e5ec0a28497e54b783713d3cf8fb7b48626f75b9500a7b1b561979c0','build-supervised-controls.py':'2280cf896d81bd6df6405cdf45ccab7c1fbd91062576690508f463f507c444af','build-supervised-technical.txt':'8ff7f0a656bd0c7cc9888a63a9e5005eff7265295681d657307eb3e3b8140afa','SUPERVISOR-SEAL.md':'739910d607465c0e59eee4495c490c2e40d1788b450b9322393c79a2a1796e55'}
checks=[]
def ck(x,n):assert x,n;checks.append(n)
def bad(f,n):
 try:f()
 except (ValueError,KeyError,OSError):checks.append(n);return
 raise AssertionError(n)
for p,v in pins.items():ck(hashlib.sha256((A/p).read_bytes()).hexdigest()==v,'pin:'+p)
spec=importlib.util.spec_from_file_location('disabled_builder',A/'build-actual-r4r1-r1.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
ck(m.EXPECTED_INDEPENDENT_REVIEW_RECORD_SHA is None,'default_seal_absent')
bad(m.build,'unapproved_build_refused_before_source')
ck(not m.OUT.exists(),'no_actual_build')
# Read isolated artificial receipts only, no actual source metadata/prelock/service.
F=A/'supervisor-gate-artificial'
qpin=g.sha((F/'cohort-lock.private.json').read_bytes());apin=g.sha((F/'history-closure-authority.private.json').read_bytes())
intervals={'history-pair':(900000000,1100000000),'live-first':(1900000000,2100000000)}
bad(lambda:g.verify_records(F,qpin,apin,intervals),'existing_artificial_hold_refused')
# Safe copied synthetic control; author HOLD marker not copied because isolated fixture only.
C=R/'copy';shutil.copytree(F,C,ignore=shutil.ignore_patterns('supervisor-live-first-hold.json'))
g.verify_records(C,qpin,apin,intervals);ck(True,'fixed_artificial_service_intervals_bind_source')
bad(lambda:g.verify_records(C,qpin,apin,{'history-pair':intervals['history-pair'],'live-first':(1900000000,2001000000)}),'source_commit_equal_exit_refused')
# Static compile-only artifact check. No build or entry execution.
B=A/'builder-supervised-compile-artificial-private'
v=(B/'source_verifier_r4r1.py').read_text();ck('gate.verify_fixed(APPROVED_SOURCE_LOCK,APPROVED_CLOSURE_AUTHORITY)' in v,'compiled_runtime_gate_recheck')
for n in ('worker.py','task_store.py'):
 p=B/'candidate/src/df_fr_runtime'/n;ck(hashlib.sha256(p.read_bytes()).hexdigest()==m.BASE_PINS[n],'native_base_unchanged:'+n)
ck(not(B/'actual-native-first-private').exists(),'synthetic_compile_no_entry')
out={'status':'GO_SCOPED_DISABLED_NATIVE_SEAL_TEMPLATE_ONLY','checks':checks,'count':len(checks),'actual_build_exists':False,'actual_source_access':0,'actual_systemctl_calls':0,'network_requests':0,'real_orders':0,'exact_invocation_uuid_independent_readback':'NOT_IMPLEMENTED_INTERVAL_SCOPE_ONLY','future_requires_actual_exact_normal_exit_and_source_interval_and_no_hold':True}
with (R/'cold-receipt.json').open('x') as f:json.dump(out,f,sort_keys=True)
print(json.dumps(out,sort_keys=True))
