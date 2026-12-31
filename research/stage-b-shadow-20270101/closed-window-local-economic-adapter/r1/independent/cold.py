import ast,contextlib,copy,hashlib,json,os,sqlite3,stat,subprocess,sys,tempfile,zipfile
from pathlib import Path
import adapter as a
from df_fr_shadow_evidence.test_analysis import Fixture,connect,FEE,step
D=Path(__file__).resolve().parent;A=Path.home()/'df-fr-closed-window-econ-adapter-20270101'
n=0
def ck(v):
 global n
 assert v;n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,TypeError,FileExistsError,OSError):ck(True)
 else:raise AssertionError('expected HOLD')
ck(a.sha(A/'adapter.py')=='2a678d88eb2b615aaf94135960242a9089b68f87cf33ea9d7d9580ac69d2c133')
ck(a.sha(D/'adapter.py')==a.sha(A/'adapter.py'));a.pins()
z=Path('/mnt/d/Backup/Documents/ChatGPT/DF-FR-NodeProbe/2026-12-31/df-fr-shadow-economic-evidence/outputs/r1/df-fr-shadow-economic-evidence-r1.zip')
with zipfile.ZipFile(z) as f:
 for p,h in a.PINS.items():ck(f.read('df_fr_shadow_evidence/'+p)==(D/'df_fr_shadow_evidence'/p).read_bytes())
t=dict(status='SYSTEMD_STOP_POST_RECEIPT',started=True,service_result='success',exit_code_kind='exited',exit_status='0',child_final_present=True,child_technical_present=True,child_hold_present=False)
tech=dict(status='PASS_BASE_SPOT_LONG_AUTONOMOUS_REFERENCE_PILOT',decision_locks=191,settled_reference_intervals=189,paired_all_arm_prefix=189,pending_unscored_decisions=2,paired_arm_count=5,new_ws=0,new_get=0,real_orders=0,actual_fills=0,economic_values_output=0,raw_market_values_output=0,formal_qualification='NOT_EVALUATED',absolute_clock='HOLD')
f={'status':'FINAL_GUARDED_REFERENCE_PILOT'};a.terminal_gate(t,tech,tech,f,False);ck(True)
for k,v in [('status','OTHER'),('started',1),('service_result','signal'),('exit_code_kind','killed'),('exit_status',0),('child_technical_present',False),('child_hold_present',1)]:
 reject(lambda:a.terminal_gate(dict(t,**{k:v}),tech,tech,f,False))
for k,v in [('decision_locks',190),('real_orders',False),('actual_fills',1),('paired_all_arm_prefix',188),('absolute_clock','PASS'),('new_ws',1),('formal_qualification','PASS')]:
 x=dict(tech,**{k:v});reject(lambda:a.terminal_gate(t,x,x,f,False))
reject(lambda:a.terminal_gate(t,tech,tech,{'status':'OTHER'},False));reject(lambda:a.terminal_gate(t,tech,tech,f,True))
with tempfile.TemporaryDirectory(dir=D) as name:
 d=Path(name);fx=Fixture(d,191);before=fx.path.read_bytes()
 def calc(src=None,fee=FEE):
  with contextlib.closing(connect(fx.path,'ro')) as q:
   q.execute('BEGIN')
   return a.evaluate(q,fx.source if src is None else src,fx.scope,fx.epoch,fx.marker,fx.arm,fee,step)
 r=calc();ck((r['witnessed_decisions'],r['paired_intervals'],r['pending_unscored'])==(191,189,2));ck(r['uncertainty']['status']==r['terminal']=='UNKNOWN')
 bad=copy.deepcopy(fx.source);bad[53]['event']['received_mono_ns']+=1;reject(lambda:calc(bad))
 bad=copy.deepcopy(fx.source);bad[55]['event']['session_id']='GEN-9-SEG-9';reject(lambda:calc(bad))
 reject(lambda:calc(fx.source+fx.source));reject(lambda:calc(fee=.02));ck(before==fx.path.read_bytes())
 a.save_private(d,r);out=d/'actual-economic.private.json';ck(stat.S_IMODE(out.stat().st_mode)==0o600);old=out.read_bytes();reject(lambda:a.save_private(d,r));ck(out.read_bytes()==old)
 badfolder=d/'badmode';badfolder.mkdir(mode=0o755);reject(lambda:a.save_private(badfolder,r))
 sym=d/'folderlink';sym.symlink_to(badfolder);reject(lambda:a.save_private(sym,r))
 sy=d/'sy';sy.symlink_to(out);reject(lambda:a.private_bytes(sy))
 # Precisely extracted production manifest/phase block, no actual() run or original DB read.
 tree=ast.parse((D/'adapter.py').read_text());actual=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='actual')
 first=next(i for i,x in enumerate(actual.body) if isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id=='man' for y in x.targets))
 end=next(i for i,x in enumerate(actual.body) if isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id=='marker_bytes' for y in x.targets))
 block=compile(ast.Module(body=actual.body[first:end],type_ignores=[]),'phase-only','exec')
 code=d/'dummy_observer.py';code.write_text('# synthetic')
 W=d/'fake_resident';W.mkdir()
 man={'kind':'ACTUAL_FUTURE','candidate':str(code),'fixture_mode':None,'unit':'df-fr-resident-observer-base-spot-r1r2-20261231','runtime_s':12090,'wrapper_sha256':a.WRAP_SHA,'pins':{str(code):a.OBS_SHA}}
 phases={'manifest.json':man,'submitted.json':{'status':'SUBMITTED_ONCE','mono_ns':1},'started.json':{'status':'STARTED_ONCE','mono_ns':2},'submission-return.json':{'status':'SYSTEMD_RUN_RETURN','returncode':0}}
 def run_phase(ph):
  env={'read':lambda p:ph[p.name],'W':W,'code':code,'need':a.need,'Path':Path,'OBS_SHA':a.OBS_SHA,'WRAP_SHA':a.WRAP_SHA,'sha':lambda p:a.OBS_SHA if p==code else a.WRAP_SHA}
  exec(block,env)
 run_phase(phases);ck(True)
 # Counterexample: malformed phase tags/kind and false returncode pass present checks.
 counterfeit=copy.deepcopy(phases)
 counterfeit['manifest.json']['kind']='SYNTHETIC'
 counterfeit['submitted.json']['status']='WRONG'
 counterfeit['started.json']['status']='WRONG'
 counterfeit['submission-return.json']={'status':'WRONG','returncode':False}
 run_phase(counterfeit);ck(True)
 # Wrong exact source pin still rejected, test discriminant.
 mismatch=copy.deepcopy(phases);mismatch['manifest.json']['pins'][str(code)]='wrong';reject(lambda:run_phase(mismatch))
# Main stdout + stderr suppression under synthetic actual stub, process only.
for mode in ('success','failure'):
 lines=["import adapter as a,sys,os","sys.argv=['stub','--actual']","def fake():"," print('PRIVATE_SENTINEL_STDOUT',flush=True)"," os.write(1,b'PRIVATE_SENTINEL_FD1')"," os.write(2,b'PRIVATE_SENTINEL_FD2')"]
 if mode=='failure':lines.append(" raise RuntimeError('PRIVATE_SENTINEL_EXCEPTION')")
 lines.extend(["a.actual=fake","raise SystemExit(a.main())"])
 script=chr(10).join(lines)
 p=subprocess.run([sys.executable,'-B','-c',script],cwd=D,capture_output=True)
 ck(b'PRIVATE_SENTINEL' not in p.stdout+p.stderr and not p.stderr)
 rr=json.loads(p.stdout);ck(rr['status']==('PASS_LOCAL_DESCRIPTIVE_PRIVATE_ONLY' if mode=='success' else 'HOLD_CLOSED_WINDOW_ADAPTER'))
 ck(rr['economic_values_output']==rr['raw_values_output']==rr['private_hashes_output']==0)
print(json.dumps({'status':'HOLD_EXACT_PHASE_BINDING','independent_checks':n,'counterexample':'MALFORMED_MANIFEST_KIND_AND_PHASE_TAGS_ACCEPTED','normal_synthetic_economics':'PASS_191_189_2','actual_reads':0,'actual_run':False,'new_requests':0,'real_orders':0,'private_values_output':0},sort_keys=True))
