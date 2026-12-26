# Parameterized reproduction of measured script. Only local workspace/python paths replaced.
# Original execution script SHA256: de046e35d9ae9732907f029316428ef960bf52c2fd37649b13421a5ec9c9dde4.
# Run with the original X06-A directory and existing verified rc11 interpreter:
# python -B reproduce.py <X06-A directory> <rc11 python>
# This parameterized copy was not rerun; the original path-bound script actually ran.
import hashlib,json,os,pathlib,resource,subprocess,sys,time
P=pathlib.Path(sys.argv[1]).resolve()
py=str(pathlib.Path(sys.argv[2]).absolute())
source_pins={'freeze.json':'bbb07a5edad9f18694031a1c5939417ab70de7dc630cf5f1ae536d8e8e885d7b','worker.py':'24a48ceb21c964d9b4bff489d679002a38dc1eaaf2c6d3c2d8e3fab95bc3dd38','native_p2f.py':'e5cc04a1c7655a704a6ae49f5d2948feff9b2ff99bbd71281cc98ebdad51fa8a','result.json':'cc19351881bbb7e930500342dc0e37fbcc409fb9dfc5940c3823da4ee5a3a154'}
for n,h in source_pins.items():assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
fixed=json.loads((P/'result.json').read_bytes())['arms'][0]['cases']
volatile={'native_s','peak_rss_kib','outer_s','exit_code'}
canonical=lambda x:{k:v for k,v in x.items() if k not in volatile}
plan={'order':[1,2,4,4,2,1],'cases':4,'timeout_s':90,'sample_interval_s':0.05,'fresh_process_every_case':True,'host_cache':'uncontrolled; earlier smoke worker warmed; no cache flush; no true cold-cache claim','affinity_cpu_count':len(os.sched_getaffinity(0)),'source_pins':source_pins}
print(json.dumps({'type':'frozen-plan','plan':plan},sort_keys=True),flush=True)
def rss(pid):
 try:
  for l in pathlib.Path(f'/proc/{pid}/status').read_text().splitlines():
   if l.startswith('VmRSS:'):return int(l.split()[1])
 except (OSError,ValueError):return None
 return None
def times():
 x=resource.getrusage(resource.RUSAGE_CHILDREN);return (x.ru_utime,x.ru_stime)
for arm,w in enumerate(plan['order']):
 a=time.perf_counter();cpu0=times();pending=list(range(4));active={};cases={};samples=0;miss=0;peak=0;sample_rss_max_active=0
 while pending or active:
  while pending and len(active)<w:
   i=pending.pop(0);st=time.perf_counter();p=subprocess.Popen([py,'-B',str(P/'worker.py'),str(i)],cwd=P,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);active[i]=(p,st)
  vals=[rss(p.pid) for p,_ in active.values()];samples+=1;miss+=sum(v is None for v in vals)
  if all(v is not None for v in vals):
   if sum(vals)>peak:peak=sum(vals);sample_rss_max_active=len(vals)
  for i,(p,st) in list(active.items()):
   ended=p.poll()
   if ended is None and time.perf_counter()-st>90:p.kill();ended=p.wait()
   if ended is None:continue
   out,err=p.communicate();e=time.perf_counter()
   try:row=json.loads(out.splitlines()[-1])
   except Exception as exc:row={'decode_error':str(exc),'stdout':out}
   cases[i]={'index':i,'exit_code':ended,'outer_s':e-st,'stderr':err,'case_output':row,'exact_fixed_semantics':ended==0 and canonical(row)==canonical(fixed[i])}
   del active[i]
  if active:time.sleep(.05)
 elapsed=time.perf_counter()-a;cpu1=times();cpu=sum(y-x for x,y in zip(cpu0,cpu1))
 print(json.dumps({'type':'arm','arm':arm,'workers':w,'wall_s':elapsed,'child_cpu_s':cpu,'child_cpu_s_per_wall_s':cpu/elapsed,'aggregate_worker_rss_sampled_peak_kib':peak,'peak_active_workers':sample_rss_max_active,'sample_count':samples,'missing_worker_observations':miss,'cases':[cases[i] for i in sorted(cases)]},sort_keys=True),flush=True)
 if not all(c['exact_fixed_semantics'] for c in cases.values()):break
