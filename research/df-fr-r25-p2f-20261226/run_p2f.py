import json,sys,time,subprocess,pathlib
ROOT=pathlib.Path(__file__).resolve().parent; results=[]
for n in (120,100000):
 start=time.monotonic_ns()
 try:
  p=subprocess.run([sys.executable,'-I','-B',str(ROOT/'execute_p2f.py'),str(n)],capture_output=True,timeout=120)
  (ROOT/f'stdout-{n}.txt').write_bytes(p.stdout);(ROOT/f'stderr-{n}.txt').write_bytes(p.stderr)
  try:r=json.loads(p.stdout.splitlines()[-1])
  except Exception:r={'n':n,'status':'HOLD','stdout_tail':p.stdout.decode(errors='replace')[-400:],'stderr_tail':p.stderr.decode(errors='replace')[-400:]}
  r['exit_code']=p.returncode
 except subprocess.TimeoutExpired as e:
  (ROOT/f'stdout-{n}.txt').write_bytes(e.stdout or b'');(ROOT/f'stderr-{n}.txt').write_bytes(e.stderr or b'')
  r={'n':n,'status':'HOLD_TIMEOUT','exit_code':None}
 r['outer_wall_ns']=time.monotonic_ns()-start;results.append(r);print(json.dumps(r,sort_keys=True),flush=True)
 (ROOT/'receipt-p2f.json').write_text(json.dumps(results,sort_keys=True,separators=(',',':')))
 if r['status']!='PASS_SCOPED' or r['exit_code']!=0:break
