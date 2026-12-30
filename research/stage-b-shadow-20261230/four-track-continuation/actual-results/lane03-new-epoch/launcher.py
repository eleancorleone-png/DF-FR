import base64,hashlib,importlib.util,json,os,pathlib,subprocess,sys,time
from pathlib import Path
root=Path('/home/northstarlab/df-fr-sixteen-forward-lane03-20261230-private')
os.umask(0o077)
os.chdir(root)
sys.path.insert(0,str(root))
fixed={'lock.json':'a4aeebd745deff2c78714728840fdd477416c1cc622847fba906030a995eac6f','forward.py':'5b065e39e8bee22b2c88cfa30c51cd418474cd454cd6dec2a3590fcf1d815c71','consumer.py':'206af70c5016ab714f1dff9d85083be53d68c2f3afe9f051ad023ce41f1f9e8d','controls.py':'3361124cfce4b44d254467539780c4e32c543d666fbe08ba66c9aed90f9898e0','controls-technical.json':'07c95bbbfaae611d529fc50387c7865afe65f8fa7c481475e54a25679c73ed38','protocol.json':'1471d003b6c1a087492255b16889304d532282c92cba1c12ffeed88edeee5583'}
def must(x):
 if not x: raise RuntimeError('LOCAL_PRECHECK')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def store(p,x):
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'w') as f:json.dump(x,f,sort_keys=True);f.flush();os.fsync(f.fileno())
 fd=os.open(root,os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
 must(json.loads(p.read_text())==x)
try:
 must(root.resolve()==root and root.is_dir() and set(x.name for x in root.iterdir())==set(fixed))
 must(all(not (root/n).is_symlink() and digest(root/n)==h for n,h in fixed.items()))
 import forward as f
 f.preflight();binding=f.source_binding();w=f.service_witness();f.source_unheld()
 snap=f.snapshots(f.LANE/'live.sqlite',binding,w,cut=time.monotonic_ns())
 must(snap is not None and len(snap['rows'])==6)
 f.active_segment_matches(f.LANE/'live.sqlite',snap);must(w==f.service_witness());f.source_unheld()
 store(root/'authorization.json',{'scope':'ONE_SIXTEEN_CANDIDATE_SHARED_LANE03_FORWARD_COMPETITION','lock_sha256':fixed['lock.json']})
except Exception:
 print('HOLD_PRELAUNCH_NO_RETRY');sys.exit(1)
print('ONE_NEW_LANE03_REFERENCE_WINDOW_AUTHORIZED_AND_LAUNCHED',flush=True)
status='HOLD_SUPERVISOR'
exit_code=None
try:
 result=subprocess.run(['timeout','--kill-after=5s','980s',sys.executable,'-B',str(root/'forward.py'),'actual'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=990)
 exit_code=result.returncode
 t=root/'technical.json';w=root/'final-witness.json';h=root/'terminal-hold.json'
 if exit_code==0 and t.is_file() and w.is_file() and not h.exists():
  tech=json.loads(t.read_text());wit=json.loads(w.read_text())
  must(tech['status']=='PASS_NEW_LANE03_SIXTEEN_FORWARD_COMPETITION_REFERENCE_ONLY' and tech['candidate_count']==16 and tech['reference_intervals']==11 and tech['reference_updates']==352 and tech['decision_commits']==13 and tech['subsequent_committed_bars']==12 and all(tech[k]==0 for k in ('new_get','new_ws','real_orders','market_values_output','economic_values_output','data_hashes_output')) and tech['virtual_fills'] is False)
  must(wit=={'status':'FINAL_GUARDED_REFERENCE_COMMIT','technical_sha256':digest(t)})
  status='PASS_LANE03_NEW_EPOCH_SUPERVISOR'
except Exception:pass
out={'status':status,'process_ended':True,'exit_code':exit_code,'new_get':0,'new_ws':0,'real_orders':0,'terminal_hold':(root/'terminal-hold.json').exists(),'technical_exists':(root/'technical.json').exists(),'final_witness_exists':(root/'final-witness.json').exists()}
try:store(root/'launcher-technical.json',out)
except Exception:print('HOLD_SUPERVISOR_RECEIPT');sys.exit(2)
print(json.dumps(out,sort_keys=True))
sys.exit(0 if status.startswith('PASS') else 1)
