import hashlib,json,os,re,stat,subprocess,sys,time
from pathlib import Path
PY=Path('/home/northstarlab/df-fr-online-durable-20261230-private/venv/bin/python')
SELF=Path(__file__).resolve()
def need(x):
 if not x:raise RuntimeError('VALIDATION_HOLD')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def safe(p):return p.is_absolute() and re.fullmatch(r'/[A-Za-z0-9_./-]+',str(p)) and p.resolve()==p
def record(p,d):
 fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:
  json.dump(d,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY);os.fsync(fd);os.close(fd)
def load(p,d):
 p=Path(p);need(os.getuid()==1000 and Path(sys.executable)==PY and safe(p) and h(p)==d)
 r=p.parent;need(stat.S_IMODE(r.stat().st_mode)==0o700 and r.stat().st_uid==os.getuid())
 a=json.loads(p.read_text());need(set(a)=={'kind','unit','candidate','pins','runtime_s','fixture_mode','wrapper_sha256'})
 need(a['wrapper_sha256']==h(SELF) and re.fullmatch(r'df-fr-resident-observer-[a-z0-9-]{1,70}',a['unit']))
 c=Path(a['candidate']);need(safe(c) and str(c) in a['pins'])
 if a['kind']=='ACTUAL_FUTURE':
  need(c.name=='observer.py' and c.parent.name.endswith('-private') and c.parent!=r and a['fixture_mode'] is None and a['runtime_s']==3960 and c.parent==Path.home()/'df-fr-risk-decoupling-resident-epoch60-20270102-future-private-r5' and r==Path.home()/'df-fr-resident-observer-risk-decoupling-resident-epoch60-20270102-r5-private' and a['unit']=='df-fr-resident-observer-risk-decoupling-resident-epoch60-20270102-r5')
 else:
  need(a['kind']=='SYNTHETIC' and c.parent==r.parent and c.name=='fixture.py' and a['runtime_s']==2 and a['fixture_mode'] in ('ok','bad','signal','timeout','crash'))
 return a,r,c
def pins(a):
 for name,d in a['pins'].items():
  p=Path(name);need(safe(p) and p.is_file() and h(p)==d)
def pre(a,c):
 pins(a)
 if a['kind']=='ACTUAL_FUTURE':need((c.parent/'authorization.json').is_file() and not (c.parent/'native-run-private').exists())
def gate(a,r,c):
 need((r/'submitted.json').is_file() and not (r/'terminal.json').exists());pre(a,c)
 record(r/'started.json',{'status':'STARTED_ONCE','mono_ns':time.monotonic_ns()})
 os.execv(PY,[str(PY),'-B',str(c),'actual' if a['kind']=='ACTUAL_FUTURE' else a['fixture_mode']])
def finish(a,r,c):
 x=os.getenv('SERVICE_RESULT','');y=os.getenv('EXIT_CODE','');z=os.getenv('EXIT_STATUS','')
 d={'service_result':x if x in ('success','resources','protocol','timeout','exit-code','signal','core-dump','watchdog','start-limit-hit','oom-kill') else 'UNKNOWN','exit_code_kind':y if y in ('exited','killed','dumped') else 'UNKNOWN','exit_status':z if re.fullmatch(r'[0-9]{1,3}|TERM|KILL|ABRT|SEGV|HUP|INT|PIPE|BUS',z) else 'UNKNOWN','started':(r/'started.json').is_file(),'status':'SYSTEMD_STOP_POST_RECEIPT','qualification':'NOT_EVALUATED'}
 if a['kind']=='ACTUAL_FUTURE':
  q=c.parent/'native-run-private'
  d.update(child_final_present=(q/'final-witness.json').is_file(),child_hold_present=(q/'terminal-hold.json').is_file(),child_technical_present=(q/'technical.json').is_file())
 record(r/'terminal.json',d)
def launch(a,r,c,path,digest):
 need(not (r/'started.json').exists() and not (r/'terminal.json').exists());pre(a,c)
 record(r/'submitted.json',{'status':'SUBMITTED_ONCE','mono_ns':time.monotonic_ns()})
 common=[str(PY),'-B',str(SELF)]
 props=['Type=exec','Restart=no','RuntimeMaxSec='+str(a['runtime_s'])+'s','TimeoutStopSec=2s' if a['kind']=='SYNTHETIC' else 'TimeoutStopSec=15s','KillMode=control-group','UMask=0077','NoNewPrivileges=true','StandardOutput=null','StandardError=null','ExecStopPost='+' '.join(common+['finish',path,digest])]
 cmd=['systemd-run','--user','--quiet','--collect','--unit='+a['unit']]+['--property='+p for p in props]+common+['gate',path,digest]
 rc=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=20).returncode
 record(r/'submission-return.json',{'status':'SYSTEMD_RUN_RETURN','returncode':rc});need(rc==0)
if __name__=='__main__':
 try:
  op,path,digest=sys.argv[1:];a,r,c=load(path,digest)
  if op=='launch':launch(a,r,c,path,digest)
  elif op=='gate':gate(a,r,c)
  elif op=='finish':finish(a,r,c)
  else:need(False)
 except Exception:
  print('RESIDENT_WRAPPER_HOLD',file=sys.stderr);sys.exit(1)
