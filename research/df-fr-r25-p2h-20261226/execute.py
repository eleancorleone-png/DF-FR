import resource
resource.setrlimit(resource.RLIMIT_AS,(5*1024**3//2,5*1024**3//2))
import hashlib,json,sys,pathlib,time
P=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(P))
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
assert sha((P/'native_depth.py').read_bytes())=='c2b7d851dd6a7c52680ae142d8994f3fa641cde50a2a88f97a3fe2b7204ff8d3'
b=(P/'panel.json').read_bytes();assert sha(b)=='982d8c4dba1f20628f006b9b4f3af6deb4af5df8f26a9c6b422cbb10c0d0ccec'
import native_depth as N
arm=sys.argv[1];q=next(x for x in json.loads(b) if x['arm']==arm);start=time.monotonic_ns()
try:r=N.run_case(q['case'],q['rows'],q['depths'])
except Exception as e:r={'status':'HOLD','error':type(e).__name__+':'+str(e)[:500]}
elapsed=time.monotonic_ns()-start
r=json.loads(json.dumps(r,sort_keys=True,allow_nan=False));raw=canon(r);(P/f'actual-{arm}.json').write_bytes(raw)
exact=None
if arm=='constant' and r['status']=='PASS_SCOPED':
 ref=pathlib.Path('/tmp/df-fr-p2f-run/actual-120.json').read_bytes()
 assert sha(ref)=='b25ec3fc8283afb7640ea31e6e03d7e850177b34e7a49d948122571dfd5c0360'
 assert r['depth']==[2]*120
 converted=dict(r,depth=2);exact=canon(converted)==ref
result={'arm':arm,'status':r['status'],'error':r.get('error'),'constant_historical_exact_except_depth_metadata':exact,'result_sha256':sha(raw),'bytes':len(raw),'metrics':r.get('metrics'),'oracle_rows':len(r.get('oracle',[])),'native_rows':len(r.get('rows',r.get('actual',{})).get('rows',[])),'run_case_elapsed_ns':elapsed,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'real_orders':0}
print(json.dumps(result,sort_keys=True));sys.exit(0 if r['status']=='PASS_SCOPED' and exact is not False else 2)
