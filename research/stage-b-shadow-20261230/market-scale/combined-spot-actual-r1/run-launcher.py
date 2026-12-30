from pathlib import Path
import os,sys,hashlib,json,subprocess
root=Path('/home/northstarlab/df-fr-market-scale-combined-spot-r1-20261230-private')
sys.path.insert(0,str(root));os.chdir(root);os.umask(0o077)
def ck(x):
 if not x:raise RuntimeError('PRE_CHECK')
try:
 import combined as c
 ck(root.resolve()==root and c.R==root)
 ck(hashlib.sha256((root/'combined.py').read_bytes()).hexdigest()=='8d365ed7f594aedce0636c8245f58c71ac141286918dfb9365bd3ce84aa02f89')
 ck(not any((root/x).exists() or (root/x).is_symlink() for x in ('run-authorized.json','run-attempt.json','run-technical.json','run-supervisor-technical.json')))
 ck(not list(root.glob('lane-*')))
 mods,cfg=c.config();p,t,s,j,b,m=mods
 ck(len(cfg['symbols'])==30 and len(set(cfg['symbols']))==30 and p.websocket.__version__=='1.9.2' and not c.urllib.request.getproxies())
 ck(all(p.sha(path)==v for path,v in p.G.PINS.items()))
 ck(len(p.C.candidates())==12)
 fdroot=p.ROOT/'source-fences';ck(fdroot.is_dir() and not fdroot.is_symlink())
 ck(all(not (fdroot/(q+'.lock')).exists() and not (fdroot/(q+'.lock')).is_symlink() for q in cfg['symbols']))
 url=c.WS+'/'.join(q.lower()+'@kline_1m' for q in cfg['symbols']);ck(all(len(url+'#lane='+q)<=1024 for q in cfg['symbols']))
 c.save(root/'run-authorized.json',{**c.auth('ONE_COMBINED_SPOT_SOURCE_BOUNDED'),'selected_count':len(cfg['symbols']),'prelock_private_sha':c.sha(root/'batch-prelock.private.json')})
except Exception:
 print('HOLD_COMBINED_RUN_PRECONDITION_NO_RETRY');sys.exit(1)
print('ONE_COMBINED_SPOT_30_BOUNDED_RUN_LAUNCHED',flush=True)
r=subprocess.run(['timeout','--kill-after=5s','520s',sys.executable,'-B',str(root/'combined.py'),'run'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
safe={'exit_code':r.returncode,'process_ended':True,'attempt_marker':(root/'run-attempt.json').is_file(),'technical_exists':(root/'run-technical.json').is_file(),'status':'HOLD_RUN_SUPERVISOR'}
try:
 q=json.loads((root/'run-technical.json').read_text());allowed=('attempts','handshake_101','selected','received_frames','durable_witnesses','closed_unique','actual_lane_receipt_count','local_held_lanes','raw_market_values_output','data_hashes_output','economic_values_output','real_orders')
 ck(all(type(q[k]) is int and q[k]>=0 for k in allowed))
 ck(all(q[k]==0 for k in ('raw_market_values_output','data_hashes_output','economic_values_output','real_orders')))
 ck(q['status'] in ('HOLD','HOLD_BOUNDED_SOURCE_OR_DURABILITY','HOLD_TRANSPORT_SHUTDOWN','HOLD_INCOMPLETE_BATCH_OR_LOCAL_LANES','HOLD_JOURNAL_READBACK','PASS_BOUNDED_BATCH_SOURCE_REFERENCE_ONLY'))
 safe.update({k:q[k] for k in allowed});safe['child_status']=q['status']
 if r.returncode==0 and q['status']=='PASS_BOUNDED_BATCH_SOURCE_REFERENCE_ONLY' and q['attempts']==1 and q['handshake_101']==1 and q['selected']==q['actual_lane_receipt_count']==30 and q['closed_unique']==q['durable_witnesses'] and q['local_held_lanes']==0:
  safe['status']='PASS_COMBINED_30_BOUNDED_SUPERVISOR'
except Exception:pass
try:c.save(root/'run-supervisor-technical.json',safe)
except Exception:print('HOLD_SUPERVISOR_RECEIPT');sys.exit(2)
print(json.dumps(safe,sort_keys=True));sys.exit(0 if safe['status'].startswith('PASS') else 1)
