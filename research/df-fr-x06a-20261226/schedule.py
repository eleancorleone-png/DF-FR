import concurrent.futures as cf,subprocess,sys,pathlib,json,time,os
P=pathlib.Path(__file__).parent;f=json.loads((P/'freeze.json').read_bytes());out=[]
def run_case(i,workers):
 a=time.perf_counter();r=subprocess.run([sys.executable,str(P/'worker.py'),str(i)],capture_output=True,text=True,timeout=90)
 (P/f'workers-{workers}-case-{i}.stderr').write_text(r.stderr)
 (P/f'workers-{workers}-case-{i}.stdout').write_text(r.stdout)
 return {'exit_code':r.returncode,'outer_s':time.perf_counter()-a,**json.loads(r.stdout.splitlines()[-1])}
for w in f['workers']:
 t=time.perf_counter()
 with cf.ThreadPoolExecutor(max_workers=w) as pool:
  work=list(pool.map(lambda i:run_case(i,w),range(len(f['cases']))))
 out.append({'workers':w,'wall_s':time.perf_counter()-t,'cases':work})
 (P/'result.json').write_text(json.dumps({'status':'RUNNING','arms':out},sort_keys=True))
 print(w,round(out[-1]['wall_s'],3),[x['status'] for x in work],flush=True)
 if not all(x['status']=='PASS_SCOPED' and x['exit_code']==0 for x in work):break
def sem(a):return [{k:v for k,v in x.items() if k not in ('native_s','peak_rss_kib','outer_s')} for x in a['cases']]
passed=len(out)==len(f['workers']) and all(x['exit_code']==0 for a in out for x in a['cases']) and all(sem(a)==sem(out[0]) for a in out)
(P/'result.json').write_text(json.dumps({'status':'PASS_SCOPED' if passed else 'HOLD','arms':out,'cpu_affinity_count':len(os.sched_getaffinity(0)),'real_orders':0,'scope':f['scope']},sort_keys=True))
assert passed
