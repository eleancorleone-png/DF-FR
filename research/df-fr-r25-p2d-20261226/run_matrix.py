import os,subprocess,sys,json,hashlib,time,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parent;out=ROOT/'runs';out.mkdir(exist_ok=False)
orders=[['direct','1','2','4'],['4','2','1','direct'],['2','direct','4','1']]
env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1')
ref=None;alltiming=[]
for j,order in enumerate(orders):
 for m in order:
  p=out/f'{j}-{m}.json';s=time.perf_counter_ns();rr=subprocess.run([sys.executable,'-I','-B',str(ROOT/'benchmark.py'),m,str(p)],env=env,capture_output=True,text=True,timeout=120);wall=time.perf_counter_ns()-s
  if rr.returncode:
   print(json.dumps({'status':'HOLD','round':j,'mode':m,'returncode':rr.returncode,'error':rr.stderr[-1200:],'completed':alltiming},sort_keys=True),flush=True);sys.exit(2)
  z=json.loads(rr.stdout);d=json.loads(p.read_bytes());assert d['rows']==1600000 and len(d['cases'])==160
  if ref is None:ref=d['cases']
  assert d['cases']==ref,('MISMATCH',j,m)
  z.update(round=j,full_outer_ns=wall);alltiming.append(z);print(json.dumps(z,sort_keys=True),flush=True)
med={m:statistics.median(x['full_outer_ns'] for x in alltiming if x['mode']==m) for m in orders[0]}
result={'status':'PASS_CORRECTNESS_SCOPED','all_runs':alltiming,'median_ns':med,'four_vs_one':med['1']/med['4'],'four_vs_direct':med['direct']/med['4'],'matched_case_digest':alltiming[0]['case_digest'],'rows_each':1600000,'formal_m8':'HOLD','speedup_gate_1_5_against_both':min(med['1']/med['4'],med['direct']/med['4'])>=1.5,'resource_note':'fresh outer process, OS cache not controlled; max individual worker RSS not aggregate'}
(ROOT/'matrix-receipt.json').write_text(json.dumps(result,sort_keys=True)+'\n')
print(json.dumps(result,sort_keys=True))
