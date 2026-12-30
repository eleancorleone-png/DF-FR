from pathlib import Path
import os,sys,subprocess,hashlib,json
root=Path('/home/northstarlab/df-fr-market-scale-combined-spot-service-r2-20261230-private')
sys.path.insert(0,str(root));os.chdir(root);os.umask(0o077)
unit='df-fr-spot-combined-r1.service'
def ck(x):
 if not x:raise RuntimeError('PRECHECK')
try:
 import persistent as p
 ck(p.R==root and root.resolve()==root and hashlib.sha256((root/'persistent.py').read_bytes()).hexdigest()=='9543684f8059681914a0a7708b2e521e715f318438e88fce49e16e1edc0789d6')
 ck(hashlib.sha256((root/unit).read_bytes()).hexdigest()=='e3b414f23bfe3e8903a4299cb2278c9795bd3ba7eca14f3181477eec7eb6ac5b')
 def show():
  x=subprocess.run(['systemctl','--user','show',unit,'-p','LoadState','-p','ActiveState','-p','SubState','-p','MainPID','-p','NRestarts','-p','FragmentPath','-p','Result'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,timeout=5)
  return dict(z.split('=',1) for z in x.stdout.splitlines() if '=' in z)
 x=show();ck(x.get('LoadState')=='not-found' and x.get('ActiveState')=='inactive')
 c,mods,binding=p.config(True)
 ck(p.enough_epoch(c,binding) and p.bounded_fences_released(mods[0],binding['symbols']))
 ck(len(binding['symbols'])==30 and not any((root/x).exists() or (root/x).is_symlink() for x in ('start-authorized.json','epochs','lanes','service.writerlock')))
 c.save(root/'start-authorized.json',p.auth(c))
except Exception:
 print('HOLD_PERSISTENT_START_PRECONDITION_NO_RETRY');sys.exit(1)
out={'status':'HOLD_ACTIVATION','link':False,'reload':False,'start':False,'real_orders':0}
try:
 for k,args in [('link',['link',str(root/unit)]),('reload',['daemon-reload']),('start',['start',unit])]:
  x=subprocess.run(['systemctl','--user']+args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=25)
  ck(x.returncode==0);out[k]=True
 x=show();ck(Path(x.get('FragmentPath','')).resolve()==root/unit and x.get('ActiveState')=='active' and x.get('SubState')=='running' and int(x.get('MainPID','0'))>0)
 out.update({'status':'PASS_CURRENT_USER_COMBINED_ACTIVATION_REQUEST_ONLY','active':'active','running':True,'pid_present':True,'restarts':int(x.get('NRestarts','0'))})
except Exception:pass
try:c.save(root/'activation-technical.json',out)
except Exception:print('HOLD_ACTIVATION_RECEIPT');sys.exit(2)
print(json.dumps(out,sort_keys=True));sys.exit(0 if out['status'].startswith('PASS') else 1)
