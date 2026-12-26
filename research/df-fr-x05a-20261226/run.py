import pathlib,json,hashlib,time
import native_stream as N
p=pathlib.Path(__file__).parent
f=json.loads((p/'freeze.json').read_text())
for n,s in f['pins'].items():assert hashlib.sha256((p/n).read_bytes()).hexdigest()==s
panel=json.loads((p/'panel.json').read_bytes())
out=[]
for chunk in f['chunk_sizes']:
 for c in panel['cases']:
  start=time.perf_counter()
  try:
   r=N.run_case(c,panel['rows'],panel['depths'],chunk)
   canonical=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
   baseline=json.loads((p/(c['arm']+'.json')).read_bytes())
   eq=canonical(r)==canonical(baseline)
   (p/f"result-{chunk}-{c['arm']}.json").write_text(canonical(r))
   out.append({'chunk':chunk,'arm':c['arm'],'status':r['status'],'exact':eq,'sha256':hashlib.sha256(canonical(r).encode()).hexdigest(),'elapsed_s':time.perf_counter()-start,'error':r.get('error')})
  except Exception as e:
   out.append({'chunk':chunk,'arm':c['arm'],'status':'HOLD_EXCEPTION','exact':False,'error':type(e).__name__+': '+str(e)[:250]})
print(json.dumps({'status':'PASS_SCOPED' if all(x['exact'] for x in out) else 'HOLD','results':out,'new_real_data':False,'real_orders':0,'memory_gain':'NOT_MEASURED','note':'full input built before chunking; parity only, not memory or speed'},sort_keys=True))
