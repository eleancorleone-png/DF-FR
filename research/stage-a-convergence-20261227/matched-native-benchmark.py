"""Fixed matched native performance measurement. Existing provider data and prior policy set only.
No new candidate search, no live trading, all task results independently audited and preserved."""
from pathlib import Path
import hashlib,json,os,time,math,multiprocessing as mp,importlib.util,sys,subprocess,mmap,ctypes,statistics
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
from decimal import Decimal as D
P=Path(__file__).resolve().parent
SRC=P/'native-week-5s-catalog-probe.py';PIN='d926fff72ef9d306ee6cacb3588a6858e3aefac3c1ac72f8c379faae1b962308'
ROOT=P/'matched-full-benchmark-private';M=None
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def init():
 global M
 assert sha(SRC)==PIN
 spec=importlib.util.spec_from_file_location('native_fixed_catalog_worker',SRC);M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
def task(policy,cap):
 st=time.perf_counter();r=M.run(policy,D(cap));a=M.audit(r)
 return dict(result=r,pid=os.getpid(),elapsed=time.perf_counter()-st,native_audit_checks=a['events_checked'])
def rss(pid):
 try:
  with open(f'/proc/{pid}/status') as f:
   for l in f:
    if l.startswith('VmRSS:'):return int(l.split()[1])
 except (FileNotFoundError,ProcessLookupError):return 0
 return 0
def progress(x):
 temp=ROOT/'progress.tmp';temp.write_text(json.dumps(x,sort_keys=True,indent=2));os.replace(temp,ROOT/'progress.json')
def measure_residency(files,drop=False):
 total=resident=0;errors=[];page=os.sysconf('SC_PAGE_SIZE');f=ctypes.CDLL(None,use_errno=True).mincore
 f.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p];f.restype=ctypes.c_int
 for p in files:
  try:
   fd=os.open(p,os.O_RDONLY)
   try:
    n=p.stat().st_size;cnt=(n+page-1)//page
    if drop:
     os.fsync(fd);os.posix_fadvise(fd,0,0,os.POSIX_FADV_DONTNEED)
    with mmap.mmap(fd,0,access=mmap.ACCESS_COPY) as m:
     addr=ctypes.addressof(ctypes.c_char.from_buffer(m));v=(ctypes.c_ubyte*cnt)()
     if f(addr,n,ctypes.byref(v)):raise OSError(ctypes.get_errno(),'mincore')
     total+=cnt;resident+=sum(x&1 for x in v)
   finally:os.close(fd)
  except Exception as e:errors.append({'file':p.name,'type':type(e).__name__})
 return dict(page_bytes=page,measured_pages=total,resident_pages=resident,measurement_errors=errors,drop_advisory=drop)
def file_guard(paths):
 assert sha(P/'native-catalog-private-manifest.json')=='b38b69a78cdfbc7a727945006930c7b4ff670072a803a2d17a7cee122fc8f45b'
 assert sha(P/'freeze-100-jobs.json')=='6a77278374bf4b6f11c088492609713f09906b8484d29b9c4e303167a52b406b'
 assert sha(SRC)==PIN
 for p in paths:assert p.is_file()
def full_audit(run):
 # Reuse exact original independent arithmetic, adding only immutable aggregate export.
 p=P/'native-100-panel-independent-risk.py';s=p.read_text();needle='summary=[]'
 assert s.count(needle)==1
 s=s.replace(needle,"(P/'per-case-independent-metrics-private.json').write_text(json.dumps(out,default=str,sort_keys=True,separators=(',',':')))\n"+needle)
 dst=run/'independent-audit.py';dst.write_text(s)
 for name in ('freeze-100-jobs.json','native-week-strategy-inputs-private.json'):
  (run/name).symlink_to(P/name)
 stdout=run/'independent-audit-summary.json';err=run/'independent-audit-error.txt'
 peak=0
 with stdout.open('x') as o,err.open('x') as e:
  q=subprocess.Popen([sys.executable,str(dst)],stdout=o,stderr=e)
  while q.poll() is None:
   peak=max(peak,rss(os.getpid())+rss(q.pid)+sum(rss(p.pid) for p in mp.active_children() if p.pid));time.sleep(.2)
  assert q.returncode==0, 'independent full audit failed'
 j=json.loads(stdout.read_text());assert j['audited']==100 and j['missing_count']==j['failed_count']==0 and j['independent_event_checks']==53218
 return j,peak
def main():
 assert len(os.sched_getaffinity(0))>=4
 assert (P/'native-100-job-panel-private').is_dir()
 jobs=[(p,str(c)) for p in ['trend','reversion'] for c in json.loads((P/'freeze-100-jobs.json').read_bytes())['virtual_initial_capital']]
 assert len(jobs)==100
 expected={}
 for f in (P/'native-100-job-panel-private').glob('*.json'):
  x=json.loads(f.read_bytes());assert x['status']=='AUDITED';expected[(x['policy'],str(x['cap']))]=x['result']
 assert set(expected)==set(jobs)
 catalog=list(sorted((P/'native-catalog-120804-private').rglob('*.parquet')))
 paths=catalog+[P/'native-week-strategy-inputs-private.json',P/'native-week-strategy-first-private.json',P/'native-catalog-private-manifest.json']
 file_guard(paths);ROOT.mkdir(mode=0o700,exist_ok=False)
 passes=[];all_start=time.perf_counter();run_order=['1-cold','2-cold','4-cold-1','4-warm-1','4-cold-2','4-warm-2','4-cold-3','4-warm-3']
 initial={'plan':run_order,'fixed_plan_sha256':sha(P/'freeze-100-jobs.json'),'catalog_manifest_sha256':sha(P/'native-catalog-private-manifest.json'),'affinity_cpu_count':len(os.sched_getaffinity(0)),'actual_pid':os.getpid(),'started_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'status':'RUNNING'}
 progress(initial)
 def batch(pool,label,workers,cache,start):
  run=ROOT/label;run.mkdir(mode=0o700);out=run/'native-100-job-panel-private';out.mkdir(mode=0o700)
  futures={pool.submit(task,p,c):(i,p,c) for i,(p,c) in enumerate(jobs)};remaining=set(futures);done_records=[];errors=[];peak=0;workers_seen=set()
  while remaining:
   done,remaining=wait(remaining,timeout=1,return_when=FIRST_COMPLETED)
   peak=max(peak,rss(os.getpid())+sum(rss(p.pid) for p in mp.active_children() if p.pid))
   if peak>8*1024*1024 or time.perf_counter()-start>1800:
    errors.append({'status':'RESOURCE_GUARD','reason':'RSS_8G' if peak>8*1024*1024 else 'PASS_30MIN_TIMEOUT'})
    for p in mp.active_children():p.terminate()
    for f in remaining:f.cancel()
    break
   for f in done:
    i,p,c=futures[f]
    try:
     r=f.result();assert r['result']==expected[(p,c)]
     workers_seen.add(r['pid']);done_records.append(r)
     key=f'{i:03d}-{p}-{c}';payload={'key':key,'policy':p,'cap':c,'status':'AUDITED','result':r['result'],'native_audit_checks':r['native_audit_checks'],'task_elapsed':r['elapsed']}
     with (out/(key+'.json')).open('x') as fp:json.dump(payload,fp,sort_keys=True,separators=(',',':'));fp.flush();os.fsync(fp.fileno())
    except Exception as ex:errors.append({'job':[p,c],'status':'FAILED','reason':type(ex).__name__})
   if done:
    progress({**initial,'current_pass':label,'completed_current':len(done_records),'failed_current':len(errors),'completed_passes':passes,'elapsed_overall_seconds':time.perf_counter()-all_start})
    if len(done_records)%10==0:print(label,len(done_records),'exact',flush=True)
  independent=None
  if len(done_records)==100 and not errors:
   try:independent,ap=full_audit(run);peak=max(peak,ap)
   except Exception as ex:errors.append({'status':'FULL_INDEPENDENT_AUDIT_FAILED','reason':type(ex).__name__})
  elapsed=time.perf_counter()-start;ts=sorted(r['elapsed'] for r in done_records)
  files=[(p.name,sha(p)) for p in sorted(out.glob('*.json'))]
  r={'label':label,'workers_requested':workers,'workers_observed':len(workers_seen),'cache_before':cache,'planned':100,'complete_exact':len(done_records),'failed_or_guard':len(errors),'errors':errors,'wall_seconds_including_full_audit':elapsed,'numeric_15min_met':len(done_records)==100 and not errors and elapsed<=900,'book_callbacks':sum(x['result']['dense_book_count'] for x in done_records),'virtual_orders':sum(len(x['result']['orders']) for x in done_records),'virtual_fills':sum(len(x['result']['fills']) for x in done_records),'full_independent_checks':independent['independent_event_checks'] if independent else None,'events_per_s':sum(x['result']['dense_book_count'] for x in done_records)/elapsed,'effective_tasks_per_min':60*len(done_records)/elapsed,'aggregate_virtual_time_over_wall':len(done_records)*7*86400/elapsed,'p50_task_seconds':ts[math.ceil(len(ts)*.5)-1] if ts else None,'p95_task_seconds':ts[math.ceil(len(ts)*.95)-1] if ts else None,'peak_sampled_total_rss_kib':peak,'private_result_hash_index':hashlib.sha256(json.dumps(files,separators=(',',':')).encode()).hexdigest(),'cost_metering':'UNKNOWN'}
  (run/'pass-receipt.json').write_text(json.dumps(r,sort_keys=True,indent=2));passes.append(r);print(json.dumps(r,sort_keys=True),flush=True)
  progress({**initial,'status':'RUNNING','completed_passes':passes,'current_pass':label,'completed_current':len(done_records),'failed_current':len(errors),'elapsed_overall_seconds':time.perf_counter()-all_start})
  if any(e['status']=='RESOURCE_GUARD' for e in errors):raise RuntimeError('resource guard stopped entire benchmark')
  if errors:raise RuntimeError('failed run; preserve evidence without blind retry')
 def group(workers,cold,warm=None):
  start=time.perf_counter();c=measure_residency(paths,drop=True)
  with ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context('spawn'),initializer=init) as pool:
   batch(pool,cold,workers,c,start)
   if warm:
    start=time.perf_counter();c=measure_residency(paths,drop=False);batch(pool,warm,workers,c,start)
 try:
  group(1,'1-cold');group(2,'2-cold')
  for i in range(1,4):group(4,f'4-cold-{i}',f'4-warm-{i}')
  assert [p['label'] for p in passes]==run_order
  cold=[p['wall_seconds_including_full_audit'] for p in passes if p['label'].startswith('4-cold')]
  warm=[p['wall_seconds_including_full_audit'] for p in passes if p['label'].startswith('4-warm')]
  x={**initial,'status':'ACTUAL_MATCHED_FULL_NATIVE_PANEL_COMPLETE','completed_passes':passes,'overall_elapsed_seconds':time.perf_counter()-all_start,'matched_cold_4_vs_1':passes[0]['wall_seconds_including_full_audit']/passes[2]['wall_seconds_including_full_audit'],'matched_cold_2_vs_1':passes[0]['wall_seconds_including_full_audit']/passes[1]['wall_seconds_including_full_audit'],'four_cold_median':statistics.median(cold),'four_cold_worst':max(cold),'four_warm_median':statistics.median(warm),'four_warm_worst':max(warm),'formal_market_rule_scope':'HOLD','raw_rows_public':0,'real_orders':0}
 except Exception as e:
  x={**initial,'status':'ACTUAL_MATCHED_PANEL_PARTIAL_HOLD','completed_passes':passes,'overall_elapsed_seconds':time.perf_counter()-all_start,'error_type':type(e).__name__,'error':str(e)[:200],'formal_market_rule_scope':'HOLD','raw_rows_public':0,'real_orders':0}
 (ROOT/'final-summary.json').write_text(json.dumps(x,sort_keys=True,indent=2));progress(x);print('FINAL',x['status'],'passes',len(passes),flush=True)
if __name__=='__main__':main()
