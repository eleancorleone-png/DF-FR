import resource
resource.setrlimit(resource.RLIMIT_AS,(5*1024**3//2,5*1024**3//2))
import hashlib,json,sys,pathlib,time
ROOT=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
def sha(b):return hashlib.sha256(b).hexdigest()
def need(b,m):
 if not b:raise ValueError(m)
need(sha((ROOT/'native_p2f.py').read_bytes())=='e5cc04a1c7655a704a6ae49f5d2948feff9b2ff99bbd71281cc98ebdad51fa8a','EXTENDED_PIN')
need(sha((ROOT/'panel_p2f.json').read_bytes())=='a40ec956dff67a7280c176b0e392d522305d55e89b6a14e1eb543065647961bf','PANEL_PIN')
import native_p2f as native
p=json.loads((ROOT/'panel_p2f.json').read_bytes())
size=int(sys.argv[1]);need(size in (120,100000),'ARG')
q=next(x for x in p if x['n']==size);c=q['case'];rows=q['rows']
need(native.sha(native.canon(rows))==c['rows_sha'] and native.sha(native.canon(c['signals']))==c['signal_sha'],'FIXTURE')
s=time.monotonic_ns()
try:r=native.run_case(c,rows)
except Exception as e:r={'status':'HOLD','error':type(e).__name__+':'+str(e)[:500]}
elapsed=time.monotonic_ns()-s
r=json.loads(json.dumps(r,sort_keys=True,allow_nan=False))
raw=native.canon(r);(ROOT/f'actual-{size}.json').write_bytes(raw)
summary={'n':size,'id':c['case_id'],'status':r['status'],'run_case_elapsed_ns':elapsed,'result_sha256':sha(raw),'result_bytes':len(raw),'expected_result_sha':q['expected_result_sha'],'reference_exact':sha(raw)==q['expected_result_sha'] if q['expected_result_sha'] else None,'metrics':r.get('metrics'),'oracle_rows':len(r.get('oracle',[])),'native_rows':len(r.get('rows',{}).get('rows',[])),'oracle_sha256':sha(native.canon(r.get('oracle'))) if 'oracle'in r else None,'native_actual_sha256':sha(native.canon(r.get('rows'))) if 'rows'in r else None,'error':r.get('error'),'real_orders':0,'market_requests':0}
summary['peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
print(json.dumps(summary,sort_keys=True));sys.exit(0 if r['status']=='PASS_SCOPED' and (q['expected_result_sha'] is None or summary['reference_exact']) else 2)
