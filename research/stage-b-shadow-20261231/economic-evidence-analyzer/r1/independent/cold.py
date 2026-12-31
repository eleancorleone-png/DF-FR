import ast,sys,zipfile,hashlib,json,tempfile,copy,importlib,unittest,os
from pathlib import Path
D=Path(__file__).resolve().parent
B=D.parent/'df-fr-shadow-economic-evidence/outputs'
checks=0
def ck(x,msg):
 global checks
 assert x,msg;checks+=1
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
old=B/'df-fr-shadow-economic-evidence.zip';new=B/'r1/df-fr-shadow-economic-evidence-r1.zip'
ck(sha(old)=='c2b6242e22c78eee91f62da5b99930d24602b98ce3a54af9c895b889476cee78','OLD_PIN')
ck(sha(new)=='14d6a82aa26ed28a5257b2a57d3dbb0447f6db1305e1c2c701d1e86a27e5fb76','NEW_PIN')
with zipfile.ZipFile(old) as a,zipfile.ZipFile(new) as b:
 for n in ('_paired.py','_faber.py','_native_fixture.py'):
  k='df_fr_shadow_evidence/'+n;ck(a.read(k)==b.read(k),'ECONOMIC_EXTRACT_UNCHANGED')
 funcs=lambda z:{x.name:ast.dump(x,include_attributes=False) for x in ast.parse(z.read('df_fr_shadow_evidence/analysis.py')).body if isinstance(x,ast.FunctionDef)}
 f,g=funcs(a),funcs(b)
 for n in set(f)&set(g)-{'verify_commits','diagnose','compare','analyze_window'}:
  ck(f[n]==g[n],'UNCHANGED_'+n)
 for z,alias in [(a,'old_bundle'),(b,'new_bundle')]:
  root=D/alias;root.mkdir()
  for n in ('__init__.py','_paired.py','_faber.py','_native_fixture.py','_paired.py','analysis.py','test_analysis.py'):
   target=root/n
   if not target.exists():target.write_bytes(z.read('df_fr_shadow_evidence/'+n))
sys.path.insert(0,str(D))
import old_bundle.test_analysis as OF
import new_bundle.test_analysis as NF
fields=('status','reason','witnessed_decisions','mature_intervals','paired_intervals','pending_unscored','unwitnessed_tail','lineage','arms','contrasts')
def parity(a,b):
 for k in fields:ck(a[k]==b[k],'ECONOMICS_'+k)
def fixture(mod,folder,n=20,**kwargs):
 folder.mkdir();return mod.Fixture(folder,n,**kwargs)
# Independent synthetic edits only; never open real databases.
with tempfile.TemporaryDirectory(dir=D) as t:
 root=Path(t)
 oldf=fixture(OF,root/'old',42,price_tick=1,rank=False)
 newf=fixture(NF,root/'new',42,price_tick=1,rank=False)
 oldb=oldf.analyze();base=newf.analyze();parity(oldb,base)
 ck(base['paired_intervals']==40,'40_INTERVAL')
 dbbytes=newf.path.read_bytes()
 class ArbitraryBackfilledPlan:
  def __getattribute__(self,k):raise AssertionError('unbound plan was consumed')
 for plan in (NF.Plan(40,1,(2,3)), NF.Plan(1,999,(1,)), ArbitraryBackfilledPlan()):
  for terminal in ('NORMAL_VERIFIED','RUNNING_SNAPSHOT','INTERRUPTED'):
   res=newf.analyze(plan=plan,terminal=terminal)
   ck(res['uncertainty']['status']=='UNKNOWN' and res['uncertainty']['prospective_replication']=='UNKNOWN','NO_PROSPECTIVE_INFERENCE')
   ck(res['uncertainty']['reason']=='PROSPECTIVE_PLAN_AND_TERMINAL_NOT_BOUND','UNBOUND_REASON')
   ck(res['terminal']==('UNKNOWN' if terminal=='NORMAL_VERIFIED' else terminal),'UNTRUSTED_NORMAL_LABEL')
   parity(base,res)
 ck(newf.path.read_bytes()==dbbytes,'READ_ONLY')
 # Same-origin conflict/missing/invalid at multiple positions and before/after common prefix.
 edits=[
 ('receipt',50,lambda r:r['decision'].update(state_status='OTHER'),'CONTEXT_STATUS_SNAPSHOT_MISMATCH'),
 ('state',53,lambda s:s['snapshots'].pop('53'),'CONTEXT_SNAPSHOT_STATUS_MISSING'),
 ('receipt',54,lambda r:r['decision'].pop('state_status'),'CONTEXT_STATUS_INVALID'),
 ('state',55,lambda s:s['snapshots']['55'].update(status=' '),'CONTEXT_STATUS_INVALID'),
 ('state',56,lambda s:s['snapshots']['56'].update(status='OTHER'),'CONTEXT_STATUS_SNAPSHOT_MISMATCH')]
 for j,(field,i,alter,reason) in enumerate(edits):
  x=fixture(NF,root/('edit'+str(j)),24,rank=False)
  baseline=x.analyze();x.alter_receipt(i,alter,field=field);after=x.analyze()
  ck(after['diagnosis']['matching']['status']=='UNKNOWN','INVALID_CONTEXT_UNKNOWN')
  ck(after['diagnosis']['matching']['reason']==reason,'FIXED_REASON')
  for k in ('context_not_valid','risky_plan_rank_unknown','risky_plan_rank_nonpositive'):
   ck(after['diagnosis']['matching'][k] is None,'NO_MISLEADING_COUNT')
  ck(after['diagnosis']['supply']==baseline['diagnosis']['supply'] and after['diagnosis']['selection']==baseline['diagnosis']['selection'],'LIMITED_QUARANTINE')
  parity(baseline,after)
 x=fixture(NF,root/'partial',12,missing_at=53)
 y=x.analyze();ck(y['paired_intervals']==3 and y['mature_intervals']==10,'COMMON_PREFIX')
 x.alter_receipt(60,lambda r:r['decision'].update(state_status='OTHER'))
 z=x.analyze();parity(y,z);ck(y['diagnosis']==z['diagnosis'],'OUTSIDE_COMMON_PREFIX_NOT_COUNTED')
 # Original and R1 missing arm + interrupted-tail parity.
 for j,kw in enumerate(({'missing_at':53},{'interrupted_tail':True},{'no_initial_offers':True},{'cold_context':True,'rank':False})):
  x=fixture(OF,root/('oldd'+str(j)),12,**kw);y=fixture(NF,root/('newd'+str(j)),12,**kw)
  parity(x.analyze(),y.analyze())
 # Source identity mismatch and incorrect fee still fail closed.
 x=fixture(NF,root/'scopeone',12,source='SYNTHETIC-ONE');y=fixture(NF,root/'scopetwo',12,source='SYNTHETIC-TWO')
 ck(y.analyze(verified_source=x.source)['status']=='UNKNOWN','NO_SOURCE_MIX')
 ck(x.analyze(expected_fee=.02)['status']=='UNKNOWN','FEE_MISMATCH')
# Execute R1's 15 regression tests as secondary reproduction, not independent test count.
suite=unittest.defaultTestLoader.loadTestsFromModule(NF)
result=unittest.TextTestRunner(stream=sys.stderr,verbosity=0).run(suite)
ck(result.wasSuccessful() and result.testsRun==15,'AUTHOR_SUITE')
report={'status':'GO_DESCRIPTIVE_SYNTHETIC_ONLY','independent_checks':checks,'author_regression_reproduced':result.testsRun,'real_data_reads':0,'real_execution':0,'market_requests':0,'production_deployment':False,'prospective_inference':'UNKNOWN'}
print(json.dumps(report,sort_keys=True))
