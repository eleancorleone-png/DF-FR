import json,sys,time,subprocess,pathlib
P=pathlib.Path(__file__).resolve().parent; results=[]
for arm in ['constant','changed']:
 t=time.monotonic_ns()
 try:
  p=subprocess.run([sys.executable,'-I','-B',str(P/'execute.py'),arm],capture_output=True,timeout=120)
  (P/f'stdout-{arm}.txt').write_bytes(p.stdout);(P/f'stderr-{arm}.txt').write_bytes(p.stderr)
  try:r=json.loads(p.stdout.splitlines()[-1])
  except Exception:r={'arm':arm,'status':'HOLD','stderr_tail':p.stderr.decode(errors='replace')[-500:]}
  r['exit_code']=p.returncode
 except subprocess.TimeoutExpired:r={'arm':arm,'status':'HOLD_TIMEOUT','exit_code':None}
 r['outer_wall_ns']=time.monotonic_ns()-t;results.append(r);print(json.dumps(r,sort_keys=True),flush=True)
 (P/'receipt.json').write_text(json.dumps(results,sort_keys=True,separators=(',',':')))
 if r['status']!='PASS_SCOPED' or r['exit_code']!=0:break
