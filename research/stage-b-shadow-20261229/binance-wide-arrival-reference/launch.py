"""One-shot detached launcher for prelocked isolated wide-arrival reference task."""
import os,sys,json,stat,time,hashlib,subprocess,urllib.request
from pathlib import Path
R=Path('/home/northstarlab/df-fr-binance-wide-arrival-reference-20261229-private')
PY=Path('/home/northstarlab/df-fr-wide-shadow-synthetic-20261229-private/readside-r1/venv/bin/python')
WSLIB='/home/northstarlab/df-fr-binance-ws-qualification-20261229-private/venv/lib/python3.12/site-packages'
CAPTURE_SHA='d1ecbeaeeea43f5cd8465d6198630c7c392abc5332a0c6887fc857368c9f62a5'
PROTOCOL_SHA='eb7df5f0d37364765b1f25cfa09ed93c30287efe358c5da323ceb6f1c92e3c94'
REF_SHA='83506d51eaa54893d2c9f15c48743a3c97d294cc33cbb8135eb61e4121300ba8'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exclusive(p,o):
 with p.open('x') as f:json.dump(o,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(R,os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
 assert stat.S_IMODE(p.stat().st_mode)==0o600
def main():
 os.umask(0o077)
 assert R.is_dir() and not R.is_symlink() and stat.S_IMODE(R.stat().st_mode)==0o700
 assert not urllib.request.getproxies() and PY.is_file() and Path('/usr/bin/timeout').is_file()
 assert sha(R/'capture.py')==CAPTURE_SHA and sha(R/'protocol.json')==PROTOCOL_SHA and sha(R/'reference.py')==REF_SHA
 assert json.loads((R/'lock.json').read_bytes())=={'protocol_sha256':PROTOCOL_SHA,'code_sha256':REF_SHA,'locked_ms':1798543007843}
 assert json.loads((R/'capture-synthetic-technical-receipt.json').read_bytes())['status']=='PASS_SYNTHETIC_WIDE_ARRIVAL_REFERENCE_ONLY'
 assert all(not (R/x).exists() for x in ('launch-reservation-technical.json','launch-technical-receipt.json','capture-lock.json','capture-technical-receipt.json','run-state-technical.json','closed.private.jsonl','reference-technical.json'))
 t=time.time_ns()//1000000
 exclusive(R/'launch-reservation-technical.json',{'status':'ONE_SHOT_LOCAL_PROCESS_RESERVED','launch_wall_ms':t,'capture_code_sha256':CAPTURE_SHA,'protocol_sha256':PROTOCOL_SHA,'max_network_capture_seconds':900,'watchdog_process_seconds':940,'market_requests_by_launcher':0,'real_orders':0})
 env=os.environ.copy();env['PYTHONPATH']=WSLIB;env['PYTHONDONTWRITEBYTECODE']='1'
 with (R/'process.private.stdout').open('xb') as stdout,(R/'process.private.stderr').open('xb') as stderr:
  proc=subprocess.Popen(['/usr/bin/timeout','--signal=TERM','--kill-after=5s','940s',str(PY),str(R/'capture.py'),'capture'],cwd=R,env=env,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,start_new_session=True,close_fds=True)
 result={'status':'BOUNDED_WIDE_ARRIVAL_PROCESS_STARTED','pid':proc.pid,'launch_wall_ms':t,'estimated_watchdog_term_wall_ms':t+940000,'max_network_capture_seconds':900,'watchdog_grace_seconds':5,'market_requests_by_launcher':0,'real_orders':0,'economic_values_output':0}
 exclusive(R/'launch-technical-receipt.json',result);print(json.dumps(result,sort_keys=True))
if __name__=='__main__':
 try:main()
 except Exception:print(json.dumps({'status':'HOLD_ONE_SHOT_LAUNCH_NO_RETRY','economic_values_output':0,'real_orders':0}));raise SystemExit(1) from None
