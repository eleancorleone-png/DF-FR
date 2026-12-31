import sys,os,json,hashlib,types,ast,stat,contextlib,io
from pathlib import Path
H=Path.home();P=H/'df-fr-pfr02-cost-sensitivity-pfr30-20270101-r2'
sys.path.insert(0,str(P));sys.dont_write_bytecode=True
import adapter as A
checks=0;stage='pins'
def ck(v):
 global checks
 assert v;checks+=1
try:
 ck(hashlib.sha256((P/'adapter.py').read_bytes()).hexdigest()=='82ade2e77c2dbdddb074c1a902266991b502dbf51edbe0b87c44b79fe8a8a96c')
 ck(hashlib.sha256(A.CORE.read_bytes()).hexdigest()==A.CORE_SHA=='a9d52a4e287f10aaa3197f56746c26d5ef4dbdc2dd1d4971ea6192d19dbed825')
 raw=A.read_code(A.PFR,A.PFR_SHA)
 stage='durable custody'
 file=P/'cost-sensitivity.private.json';st=file.lstat()
 ck(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid() and st.st_size>0)
 b0=file.read_bytes();saved=json.loads(b0)
 # Compile the prior fixed custody source; never call original adapter.actual().
 # Extract ONLY its historical read-only verification function and remove
 # both output writer and raw-object equality gate. Replace package call
 # with independent in-memory callback that computes and verifies A1 parity.
 M=types.ModuleType('pfr30_independent_recovery');M.__file__=str(A.PFR)
 exec(compile(raw,str(A.PFR),'exec'),M.__dict__)
 stage='prepare read-only'
 old='out=package(r,json.loads(rows[-1][5]),C,R,P,\'REFERENCE_ONLY\');q.rollback()'
 new='out=recompute_and_check(r,json.loads(rows[-1][5]),C,R,P,\'REFERENCE_ONLY\',rows,module.env[\'economic\'][\'step\']);q.rollback()'
 ck(raw.count(old)==1)
 tree=ast.parse(raw.replace(old,new,1));fn=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='actual'];ck(len(fn)==1);fn=fn[0];fn.name='historical_recompute_readonly'
 ck(len(fn.body)>=2 and isinstance(fn.body[-2],ast.Expr) and isinstance(fn.body[-1],ast.Expr) and 'R.save' in ast.unparse(fn.body[-2]) and 'R.private_input' in ast.unparse(fn.body[-1]))
 fn.body=fn.body[:-2]+[ast.Return(value=ast.Name(id='out',ctx=ast.Load()))]
 ck(all(not (isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute) and x.func.attr in ('save','write_bytes','write_text')) for x in ast.walk(fn)))
 def recompute_and_check(report,state,C,R,projection,evidence,rows,step):
  ck(evidence=='REFERENCE_ONLY' and len(rows)==30 and report['paired_intervals']==28)
  candidate=C.summarize(state,report)
  out=A.cost_package(report,state,C,R,projection,evidence,rows,step)
  core=A.cost_module()
  for a in core.ARMS:
   x=out['arms'][a]['sensitivity']['50'];prior=report['arms'][a]
   ck(x['net_compounded']==prior['net_compounded'] and x['max_period_end_drawdown']==prior['max_period_end_drawdown'] and x['direction']==core.direction(prior['net_compounded'],native=True))
  prior={x['candidate_alias']:x for x in candidate['candidate_paths']}
  ck(len(prior)==len(out['candidate_paths']))
  for x in out['candidate_paths']:
   y=prior[x['candidate_alias']]
   if x['observations']:
    v=x['sensitivity']['50'];ck(v['net_compounded']==y['as_run_lifetime_net_compounded'] and v['direction']==core.direction(y['as_run_lifetime_net_compounded'],native=True))
   else:ck(y['as_run_lifetime_net_compounded'] is None)
  pairs={(x['child_alias'],x['parent_alias']):x for x in candidate['parent_child_pairs']}
  ck(len(pairs)==len(out['parent_child_pairs']))
  for p in out['parent_child_pairs']:
   y=pairs[(p['child_alias'],p['parent_alias'])]
   ck(p['matched_origins']==y['matched_mature_origins'])
   if p['matched_origins']:ck(p['net_difference']['50']==y['child_minus_parent_overlap_net'] and p['direction']['50']==core.direction(y['child_minus_parent_overlap_net'],native=True))
   else:ck(y['child_minus_parent_overlap_net'] is None)
  ck(out['positive_candidate_counts']['50']['positive']==candidate['known_positive_complete_mature_paths'])
  return out
 M.recompute_and_check=recompute_and_check
 exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'cold-readonly-source-custody','exec'),M.__dict__)
 stage='local canonical recompute and original A1 parity'
 with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
  computed=M.historical_recompute_readonly()
 ck(type(computed['bps_risky_notional_grid']) is tuple and type(saved['bps_risky_notional_grid']) is list)
 ck(computed!=saved)
 canonical=(json.dumps(computed,allow_nan=False,sort_keys=True)+'\n').encode()
 ck(canonical==b0 and json.loads(canonical)==saved)
 st1=file.lstat();ck(file.read_bytes()==b0 and (st.st_ino,st.st_size,st.st_mtime_ns)==(st1.st_ino,st1.st_size,st1.st_mtime_ns))
 ck(saved['paired_intervals']==28 and saved['locked_decisions']==30 and saved['pending_unscored']==2 and saved['formal_qualification']=='NOT_EVALUATED')
 print(json.dumps({'status':'GO_PRIVATE_RESULT_RECOVERED_FROM_POST_SAVE_SERIALIZATION_HOLD','checks':checks,'old_adapter_hold_preserved':True,'canonical_byte_exact_match':True,'durable_file_unchanged':True,'native_a1_parity_verified':True,'full_terminal_custody_gate_verified':True,'new_market_requests':0,'actual_adapter_reruns':0,'new_private_output_files':0,'economic_values_output':0,'raw_values_output':0,'private_hashes_output':0,'qualification':'NOT_EVALUATED'},sort_keys=True))
except BaseException as ex:
 print('HOLD_PRIVATE_RECOVERY',stage,type(ex).__name__,checks);sys.exit(1)
