from pathlib import Path
import sys,os,hashlib,subprocess,json
p=Path('/home/northstarlab/df-fr-lane03-daily-source-candidate-20261230-private/timer-candidate-r1')
sys.path.insert(0,str(p));os.chdir(p);os.umask(0o077)
pins={'supervisor.py':'d4c710f99151337dd64ace1b678eab203e8fb654e8dd02fa25947f994b130dd7','df-fr-lane03-daily-preheat.service':'2c1c5f7b541516cf100941a17fe6b03e1955962aa132871a2890038129b4ed66','df-fr-lane03-daily-preheat.timer':'af80b3afee6c6effca0cd1baf7391f8cb0c3ac57591482f5d5ab039d02c97c28','df-fr-lane03-daily-first.service':'0a93f5491c4c0418cda684353f2ec80968647697df751d98f86a60d2bb10cd09','df-fr-lane03-daily-first.timer':'f23386c2a18c52e3297d30be3b4071fcae8b090b6aff85b300486ecc09442133'}
units=[k for k in pins if k.endswith(('.service','.timer'))]
def ck(x):
 if not x:raise RuntimeError('PRECONDITION')
def show(u):
 x=subprocess.run(['systemctl','--user','show',u,'-p','LoadState','-p','ActiveState','-p','SubState','-p','FragmentPath','-p','NextElapseUSecRealtime'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,timeout=5)
 return dict(z.split('=',1) for z in x.stdout.splitlines() if '=' in z)
try:
 ck(p.resolve()==p and all(not (p/k).is_symlink() and hashlib.sha256((p/k).read_bytes()).hexdigest()==v for k,v in pins.items()))
 ck(all(show(u).get('LoadState')=='not-found' and show(u).get('ActiveState')=='inactive' for u in units))
 import supervisor
 s=supervisor.source_module();q=supervisor.ROOT
 ck(set(x.name for x in q.iterdir())=={'cohort-lock.private.json'})
 s.checked_plan(q)
 ck(s.wall()<s.FIRST)
 s.save(q/'schedule-authorized.private.json',supervisor.expected_schedule(s))
except Exception:
 print('HOLD_DAILY_TIMERS_PRECONDITION_NO_RETRY');sys.exit(1)
out={'status':'HOLD_DAILY_TIMERS_INSTALL','linked':False,'reloaded':False,'timers_started':0,'services_started':0,'market_requests':0,'real_orders':0}
try:
 r=subprocess.run(['systemctl','--user','link']+[str(p/u) for u in units],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=15);ck(r.returncode==0);out['linked']=True
 r=subprocess.run(['systemctl','--user','daemon-reload'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=20);ck(r.returncode==0);out['reloaded']=True
 for u in units:
  ck(Path(show(u).get('FragmentPath','')).resolve()==p/u)
 for u in units:
  if u.endswith('.timer'):
   r=subprocess.run(['systemctl','--user','start',u],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10);ck(r.returncode==0);out['timers_started']+=1
 for u in units:
  st=show(u)
  if u.endswith('.timer'):ck(st.get('ActiveState')=='active' and st.get('SubState')=='waiting' and st.get('NextElapseUSecRealtime'))
  else:ck(st.get('ActiveState')=='inactive')
 out['status']='PASS_TWO_FUTURE_USER_TIMERS_LINKED_WAITING_ONLY'
except Exception:pass
try:s.save(p/'installation-technical.json',out)
except Exception:print('HOLD_INSTALL_RECEIPT');sys.exit(2)
print(json.dumps(out,sort_keys=True));sys.exit(0 if out['status'].startswith('PASS') else 1)
