import ast,copy,sys,json,subprocess,zipfile
from pathlib import Path
import adapter as a
D=Path(__file__).parent;A=Path.home()/'df-fr-closed-window-econ-adapter-20270101-r2';OLD=A.with_name('df-fr-closed-window-econ-adapter-20270101')
n=0
def ck(v):
 global n
 assert v;n+=1
def fail(fn):
 try:fn()
 except (ValueError,KeyError,TypeError):ck(True)
 else:raise AssertionError('expected HOLD')
ck(a.sha(A/'adapter.py')=='86f3f9326cdd0c44255330ae087fe287df4a6c49c36315af60e619d4a662360d')
ck(a.sha(A/'adapter.py')==a.sha(D/'adapter.py'));a.pins()
z=Path('/mnt/d/Backup/Documents/ChatGPT/DF-FR-NodeProbe/2026-12-31/df-fr-shadow-economic-evidence/outputs/r1/df-fr-shadow-economic-evidence-r1.zip')
with zipfile.ZipFile(z) as f:
 for p,h in a.PINS.items():ck(f.read('df_fr_shadow_evidence/'+p)==(D/'df_fr_shadow_evidence'/p).read_bytes())
F=lambda p:{x.name:ast.dump(x,include_attributes=False) for x in ast.parse(p.read_text()).body if isinstance(x,ast.FunctionDef)}
old,new=F(OLD/'adapter.py'),F(A/'adapter.py')
for k in old.keys()-{'actual'}:ck(old[k]==new[k])
ck(set(new)-set(old)=={'phase_gate'})
# Synthetic metadata only; duplicate current code/wrapper pins invalid.
code=D/'fixture-observer.py';pins={D/'fixture-source.py':'a'*64,D/'fixture-consumer.py':'b'*64}
manifest={'kind':'ACTUAL_FUTURE','candidate':str(code),'fixture_mode':None,'unit':'df-fr-resident-observer-base-spot-r1r2-20261231','runtime_s':12090,'wrapper_sha256':a.WRAP_SHA,'pins':{**{str(k):v for k,v in pins.items()},str(code):a.OBS_SHA}}
submitted={'status':'SUBMITTED_ONCE','mono_ns':1};started={'status':'STARTED_ONCE','mono_ns':2};returned={'status':'SYSTEMD_RUN_RETURN','returncode':0}
def gate(m=manifest,u=submitted,v=started,r=returned,p=pins):return a.phase_gate(m,u,v,r,code,p)
gate();ck(True)
# Exact combined prior R1 counterexample, no read or execution of actual() or original DB.
fail(lambda:gate(dict(manifest,kind='SYNTHETIC',pins={str(code):a.OBS_SHA}),dict(submitted,status='WRONG'),dict(started,status='WRONG'),{'status':'WRONG','returncode':False}))
for key,val in [('kind','SYNTHETIC'),('candidate','wrong'),('runtime_s',12090.0),('fixture_mode','fake'),('wrapper_sha256','x'),('unit','wrong'),('pins',{str(code):a.OBS_SHA}),('pins',{**manifest['pins'],'unknown':'a'*64}),('pins',{**manifest['pins'],str(code):'bad'})]:
 fail(lambda:gate(dict(manifest,**{key:val})))
for key in manifest:fail(lambda:gate({k:v for k,v in manifest.items() if k!=key}))
fail(lambda:gate(dict(manifest,unknown=True)))
for p in ({**pins,code:a.OBS_SHA},{**pins,Path.home()/'df-fr-resident-observer-wrapper-20261230-synthetic/wrapper.py':a.WRAP_SHA}):fail(lambda:gate(p=p))
for val in (0,-1,True,1.0,'1',2,3):fail(lambda:gate(u=dict(submitted,mono_ns=val)))
for val in (0,-1,True,2.0,'2',1):fail(lambda:gate(v=dict(started,mono_ns=val)))
for val in (False,True,0.0,'0',-1,143):fail(lambda:gate(r=dict(returned,returncode=val)))
fail(lambda:gate(r=dict(returned,mono_ns=3))) # no invented return timestamp
fail(lambda:gate(u=dict(submitted,status='WRONG')))
fail(lambda:gate(v=dict(started,status='WRONG')))
fail(lambda:gate(r=dict(returned,status='WRONG')))
fail(lambda:gate(u={'mono_ns':1}));fail(lambda:gate(v={'mono_ns':2}));fail(lambda:gate(r={'returncode':0}))
# Exact caller integration: actual() invokes phase gate before marker_bytes/original DB access.
actual=next(x for x in ast.parse((A/'adapter.py').read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='actual')
calls=[(x.lineno,x.func.id) for x in ast.walk(actual) if isinstance(x,ast.Call) and isinstance(x.func,ast.Name)]
phase=next(i for i,k in calls if k=='phase_gate');marker=min(i for i,k in calls if k=='private_bytes');ck(phase<marker)
# Re-run unchanged synthetic full-window controls without actual access.
rr=subprocess.run([sys.executable,'-B',str(D/'controls.py')],cwd=D,capture_output=True,text=True,check=True)
x=json.loads(rr.stdout);ck(x['checks']==18 and x['decisions']==191 and x['paired_intervals']==189 and x['pending_unscored']==2 and x['actual_reads']==0 and not x['actual_run'])
# Output suppression challenge rerun with synthetic replaced actual function.
for mode in ('success','failure'):
 lines=["import adapter as a,sys,os","sys.argv=['stub','--actual']","def fake():"," print('PRIVATE_SENTINEL_STDOUT',flush=True)"," os.write(1,b'PRIVATE_SENTINEL_FD1')"," os.write(2,b'PRIVATE_SENTINEL_FD2')"]
 if mode=='failure':lines.append(" raise RuntimeError('PRIVATE_SENTINEL_EXCEPTION')")
 lines.extend(["a.actual=fake","raise SystemExit(a.main())"])
 p=subprocess.run([sys.executable,'-B','-c',chr(10).join(lines)],cwd=D,capture_output=True)
 ck(b'PRIVATE_SENTINEL' not in p.stdout+p.stderr and not p.stderr)
 r=json.loads(p.stdout);ck(r['status']==('PASS_LOCAL_DESCRIPTIVE_PRIVATE_ONLY' if mode=='success' else 'HOLD_CLOSED_WINDOW_ADAPTER'))
 ck(r['economic_values_output']==r['raw_values_output']==r['private_hashes_output']==0)
print(json.dumps({'status':'GO_R2_SYNTHETIC_DELTA_DESCRIPTIVE_ONLY','independent_checks':n,'author_controls_replayed':18,'prior_phase_counterexample_rejected':True,'normal_synthetic_economics':'PASS_191_189_2','actual_reads':0,'actual_run':False,'private_values_output':0,'real_orders':0,'new_requests':0},sort_keys=True))
