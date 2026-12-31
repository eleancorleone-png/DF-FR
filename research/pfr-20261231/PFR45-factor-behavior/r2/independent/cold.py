import pathlib,sys,hashlib,shutil,subprocess,json,os
root=pathlib.Path('/home/northstarlab')
r1=root/'df-fr-pfr45-factor-behavior-20261231-private'
r2=root/'df-fr-pfr45-factor-behavior-r2-20261231-private'
dst=root/'df-fr-pfr45-factor-behavior-r2-independent-20261231-private';dst.mkdir(exist_ok=False)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
pins={x.name:sha(x) for x in r1.iterdir() if x.is_file()}
pins2=dict((l.split()[1],l.split()[0]) for l in (r2/'SHA256SUMS').read_text().splitlines())
assert all(sha(r2/k)==v for k,v in pins2.items())
assert sha(r2/'pfr45-r2-synthetic-evidence.tar.gz')=='102ce2be5a8d5531b903d372a2d2bab5cd693c9aa5b3d0478d487a85cf2ebd14'
codes=('bounded_ast.py','faber_kernel.py','r3_adapter_source.py','experiment.py')
for k in codes:shutil.copyfile(r2/k,dst/k)
assert all(sha(r1/k)==sha(r2/k) for k in codes[:3])
for stage in ('prepare','controls','develop','observe'):
 p=subprocess.run([sys.executable,'-B',str(dst/'experiment.py'),stage],capture_output=True)
 assert p.returncode==0,p.stderr
for k in ('plan.lock.json','controls.json','development.json','selection.lock.json','results.json','test-paths.csv'):assert sha(dst/k)==pins2[k]
assert (r1/'test-paths.csv').read_bytes()==(dst/'test-paths.csv').read_bytes()
a,b=[json.loads((p/'results.json').read_text()) for p in (r1,dst)]
assert all(a[k]==b[k] for k in ('modes','comparisons','scope','financial_qualification','no_live_data'))
def raw(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()+b'\n'
runner="""import sys,pathlib,json
sys.path.insert(0,sys.argv[1]);import experiment as m
seen=[]; orig=m.build_paths
def watch(seeds,mode,n):
 if set(seeds)&set(m.get_plan()['test_seeds']):
  pathlib.Path(sys.argv[1],'HELD_ACCESS').write_text('1')
  raise RuntimeError('HELD_ACCESS_SENTINEL')
 seen.append(len(seeds))
 return orig(seeds,mode,n)
m.build_paths=watch
try:m.observe()
except (RuntimeError,ValueError) as e:
 print(json.dumps({'reason':str(e),'dev_calls':seen}))
else:raise AssertionError('unreachable')
"""
cases=[]
for source in (r1,r2):
 for label in ('nonwinner','false_dev_rehash','metadata','drop_arm','cash_substitute','boolean_trial','pretty_json'):
  q=dst/(source.name.split('-')[-3]+'-'+label+('-r1' if source==r1 else '-r2'));q.mkdir()
  for k in codes+('plan.lock.json','development.json','selection.lock.json'):shutil.copyfile(source/k,q/k)
  s=json.loads((q/'selection.lock.json').read_text());d=json.loads((q/'development.json').read_text());p=json.loads((q/'plan.lock.json').read_text())
  if label=='nonwinner':
   i=next(i for i in range(32) if i!=s['selected']['guided']['trial']);s['selected']['guided'].update(p['plans']['guided'][i]|{'trial':i})
  if label=='false_dev_rehash':
   d['records']['guided'][0]['mean_log_wealth']+=100
   (q/'development.json').write_bytes(raw(d));s['development_sha']=sha(q/'development.json')
  if label=='metadata':s['selected']['guided']['dev_unique']=31;s['selected']['guided']['dev_score']=999
  if label=='drop_arm':del s['selected']['free']
  if label=='cash_substitute':s['selected']['guided'].update(p['baselines']['cash']|{'trial':None})
  if label=='boolean_trial':
   # Bool is an int subclass in Python and changes canonical JSON; trial valid if choose 0/1.
   s['selected']['guided'].update(p['plans']['guided'][1]|{'trial':True})
  (q/'selection.lock.json').write_bytes((json.dumps(s,indent=2)+'\n').encode() if label=='pretty_json' else raw(s))
  v=subprocess.run([sys.executable,'-B','-c',runner,str(q)],capture_output=True,text=True)
  assert v.returncode==0,(v.stderr,label)
  result=json.loads(v.stdout);held=(q/'HELD_ACCESS').exists()
  assert not any((q/k).exists() for k in ('results.json','test-paths.csv'))
  assert held==(source==r1),(label,result)
  if source==r2:
   assert result['reason'] in ('DEVELOPMENT_CANONICAL_MISMATCH','SELECTION_CANONICAL_MISMATCH')
   assert result['dev_calls']==[12]
  cases.append({'version':'R1' if source==r1 else 'R2','case':label,'held_access_attempt':held,**result})
assert all(sha(r1/k)==v for k,v in pins.items()) and all(sha(r2/k)==v for k,v in pins2.items())
out={'status':'GO_SCOPED_SYNTHETIC_CANONICAL_SELECTION','fresh_output_byte_replay':6,'unchanged_path_csv_sha256':sha(dst/'test-paths.csv'),'cases':cases,'r1_pins':pins,'r2_pins':pins2,'real_data_reads':0,'market_requests':0,'formal_qualification':'NOT_RUN'}
(dst/'technical.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(cases))

