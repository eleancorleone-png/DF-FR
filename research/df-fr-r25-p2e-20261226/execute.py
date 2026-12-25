import hashlib,json,sys,pathlib,time
ROOT=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
def sha(b):return hashlib.sha256(b).hexdigest()
def need(b,m):
 if not b:raise ValueError(m)
need(sha((ROOT/'native_extended.py').read_bytes())=='19f7c2b3057ead5b551f24750a3d089db73793dcd63e675f51db7a099dc1dc45','EXTENDED_PIN')
need(sha((ROOT/'panel.json').read_bytes())=='535e543cd5bde5f351dc3a123bc6b2637815e2fa411ac6023d65b30c4aadc556','PANEL_PIN')
import native_extended as native
p=json.loads((ROOT/'panel.json').read_bytes())
size=int(sys.argv[1]);need(size in (120,1000,10000),'ARG')
q=next(x for x in p if x['n']==size);c=q['case'];rows=q['rows']
need(native.sha(native.canon(rows))==c['rows_sha'] and native.sha(native.canon(c['signals']))==c['signal_sha'],'FIXTURE')
s=time.monotonic_ns()
try:r=native.run_case(c,rows)
except Exception as e:r={'status':'HOLD','error':type(e).__name__+':'+str(e)[:500]}
elapsed=time.monotonic_ns()-s
r=json.loads(json.dumps(r,sort_keys=True,allow_nan=False))
raw=native.canon(r);(ROOT/f'actual-{size}.json').write_bytes(raw)
summary={'n':size,'id':c['case_id'],'status':r['status'],'run_case_elapsed_ns':elapsed,'result_sha256':sha(raw),'result_bytes':len(raw),'expected_result_sha':q['expected_result_sha'],'reference_exact':sha(raw)==q['expected_result_sha'] if q['expected_result_sha'] else None,'metrics':r.get('metrics'),'oracle_rows':len(r.get('oracle',[])),'native_rows':len(r.get('rows',{}).get('rows',[])),'oracle_sha256':sha(native.canon(r.get('oracle'))) if 'oracle'in r else None,'native_actual_sha256':sha(native.canon(r.get('rows'))) if 'rows'in r else None,'error':r.get('error'),'real_orders':0,'market_requests':0}
print(json.dumps(summary,sort_keys=True));sys.exit(0 if r['status']=='PASS_SCOPED' and (q['expected_result_sha'] is None or summary['reference_exact']) else 2)
