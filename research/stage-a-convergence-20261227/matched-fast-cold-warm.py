"""Measure original frozen minute fast-load runner on exact restored development inputs.
Three fresh processes, each one cold and one warm. No candidate or OOS changes."""
import pathlib,hashlib,json,os,sys,ctypes,mmap,time,subprocess,importlib.util,contextlib,io,shutil,resource
P=pathlib.Path(__file__).resolve().parent;SRC=P/'minute-fast-load-arrow.py';OUT=P/'matched-fast-private'
PIN='db17296f7151809fc8b2de4083f8d9f2de73f9588779ab49ae24e0bcc6567545';EXPECT='ac335cea231f0fcc39cd2e8f9ddb4e9092e6fa233ee161892b3d177d5371d6b0'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def measure(files,drop):
 libc=ctypes.CDLL(None,use_errno=True);f=libc.mincore;f.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p];f.restype=ctypes.c_int
 pages=resident=0;errors=[];page=os.sysconf('SC_PAGE_SIZE')
 for p in files:
  try:
   fd=os.open(p,os.O_RDONLY)
   try:
    n=p.stat().st_size;k=(n+page-1)//page
    if drop:os.fsync(fd);os.posix_fadvise(fd,0,0,os.POSIX_FADV_DONTNEED)
    with mmap.mmap(fd,0,access=mmap.ACCESS_COPY) as mm:
     addr=ctypes.addressof(ctypes.c_char.from_buffer(mm));v=(ctypes.c_ubyte*k)()
     if f(addr,n,ctypes.byref(v)):raise OSError(ctypes.get_errno(),'mincore')
     pages+=k;resident+=sum(x&1 for x in v)
   finally:os.close(fd)
  except Exception as e:errors.append({'file':p.name,'error':type(e).__name__})
 return {'pages':pages,'resident':resident,'page_bytes':page,'errors':errors,'drop_advisory':drop}
def pair(i):
 assert sha(SRC)==PIN
 import numpy,pyarrow
 assert numpy.__version__=='2.3.5' and pyarrow.__version__=='25.0.1'
 spec=importlib.util.spec_from_file_location('fixed_minute',SRC);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 files=[P/'minute-panel-private-manifest.json',P/'year-private.sqlite',P/'btc-year-funding-private.sqlite']+[P/(x['kind']+f'-BTCUSDT-1m-{x["month"]}.zip') for x in json.loads((P/'minute-panel-private-manifest.json').read_text())]
 for phase in ['cold','warm']:
  t=time.perf_counter();cache=measure(files,phase=='cold');measurement_seconds=time.perf_counter()-t
  buf=io.StringIO();start=time.perf_counter()
  with contextlib.redirect_stdout(buf):m.main()
  elapsed=time.perf_counter()-start;v=json.loads(buf.getvalue())
  src=P/'minute-fast-load-private-results-arrow.json';digest=sha(src)
  label=f'{phase}-{i}';dst=OUT/(label+'-results-private.json')
  shutil.copyfile(src,dst)
  r={**v,'label':label,'outer_wall_seconds_including_main':elapsed,'cache_measurement_seconds':measurement_seconds,'cache_before':cache,'private_result_sha256':digest,'exact_prior_result':digest==EXPECT,'peak_session_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
  (OUT/(label+'-receipt.json')).write_text(json.dumps(r,sort_keys=True,indent=2))
  print(json.dumps(r,sort_keys=True),flush=True)
  assert digest==EXPECT and v['effective_candidates']==1000 and v['events_per_candidate']==129870 and len(cache['errors'])==0
if __name__=='__main__':
 if len(sys.argv)==2:pair(int(sys.argv[1]))
 else:
  OUT.mkdir(mode=0o700,exist_ok=False)
  for k in range(1,4):
   r=subprocess.run([sys.executable,str(pathlib.Path(__file__).resolve()),str(k)])
   if r.returncode:raise SystemExit(r.returncode)
