from pathlib import Path
import os,sys,hashlib,json,subprocess
root=Path('/home/northstarlab/df-fr-market-scale-combined-spot-r1-20261230-private')
sys.path.insert(0,str(root));os.chdir(root);os.umask(0o077)
def ck(x):
 if not x:raise RuntimeError('PRECONDITION')
try:
 import combined as c
 ck(root.resolve()==root and c.R==root)
 ck(hashlib.sha256((root/'combined.py').read_bytes()).hexdigest()=='8d365ed7f594aedce0636c8245f58c71ac141286918dfb9365bd3ce84aa02f89')
 ck(hashlib.sha256((root/'preflight.py').read_bytes()).hexdigest()=='41a90af8bcf94bfb7f2568772d7106bde9eb8a66116616ddf77c878b586b6974')
 ck(hashlib.sha256((root/'preflight-technical.json').read_bytes()).hexdigest()=='cd7987e830ea180c5d7f0228e17b344d1471afbc7797770ad54c246574398d6a')
 ck(not any((root/x).exists() or (root/x).is_symlink() for x in ('directory-authorized.json','directory-attempt.json','directory-technical.json','metadata.private.json','batch-prelock.private.json','run-authorized.json','run-attempt.json')))
 c.modules();ck(not c.urllib.request.getproxies());c.save(root/'directory-authorized.json',c.auth('ONE_COMPACT_SPOT_METADATA_GET_ONLY'))
except Exception:
 print('HOLD_DIRECTORY_PRECONDITION_NO_RETRY');sys.exit(1)
p=subprocess.run(['timeout','--kill-after=5s','40s',sys.executable,'-B',str(root/'combined.py'),'directory'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
safe={'exit':p.returncode,'attempt':(root/'directory-attempt.json').is_file(),'technical':False,'prelock':(root/'batch-prelock.private.json').is_file()}
try:
 q=json.loads((root/'directory-technical.json').read_text());ck(q.get('requests')==1 and q.get('market_values_output')==0 and q.get('connections')==0 and q.get('real_orders')==0)
 s=q.get('status');ck(s in ('PASS_BATCH_DIRECTORY_PRELOCK_ONLY','HOLD_DIRECTORY_ONCE'));safe.update({'technical':True,'status':s})
 if s.startswith('PASS'):
  ck(safe['prelock'] and type(q['eligible_metadata']) is int and type(q['selected']) is int and 1<=q['selected']<=30 and q['rank']=='UNKNOWN')
  safe.update({'eligible_metadata':q['eligible_metadata'],'selected':q['selected'],'rank':'UNKNOWN'})
 else:
  ck(q.get('reason') in ('HTTP_403','HTTP_451','HTTP_429','HTTP_418','HTTP_REJECTED','TIMEOUT','RESPONSE_SIZE','HTTP_OR_REDIRECT','CONFIGURED_PROXY_NOT_USED','PUBLIC_NETWORK_OR_TLS'))
  safe['reason']=q['reason']
except Exception:safe['status']='HOLD_DIRECTORY_UNVERIFIED_NO_RETRY'
print(json.dumps(safe,sort_keys=True))
