import json,sys,time,subprocess,pathlib
ROOT=pathlib.Path(__file__).resolve().parent
all=[]
for n in (120,1000,10000):
 t=time.monotonic_ns()
 try:
  r=subprocess.run([sys.executable,'-I','-B',str(ROOT/'execute.py'),str(n)],capture_output=True,timeout=120)
  try:x=json.loads(r.stdout.splitlines()[-1])
  except Exception:x={'n':n,'status':'HOLD','stdout':r.stdout.decode()[-500:],'stderr':r.stderr.decode()[-500:]}
  x['exit_code']=r.returncode
 except subprocess.TimeoutExpired:x={'n':n,'status':'HOLD_TIMEOUT','exit_code':None}
 x['outer_wall_ns']=time.monotonic_ns()-t;all.append(x);print(json.dumps(x,sort_keys=True),flush=True)
 (ROOT/'receipt.json').write_text(json.dumps(all,sort_keys=True))
 if x['status']!='PASS_SCOPED' or x['exit_code']!=0:break
