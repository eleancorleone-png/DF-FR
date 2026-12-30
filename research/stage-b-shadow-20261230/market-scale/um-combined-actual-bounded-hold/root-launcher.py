from pathlib import Path
import os,sys,hashlib,json,subprocess
root=Path('/home/northstarlab/df-fr-market-scale-um-combined-bounded-20261230-private')
sys.path.insert(0,str(root));os.chdir(root);os.umask(0o077)
def ck(x):
 if not x:raise RuntimeError('PRECHECK')
try:
 import bounded as z
 ck(z.R==root and root.resolve()==root and hashlib.sha256((root/'bounded.py').read_bytes()).hexdigest()=='0794e0bf27de03a28a4105cbb76bfbb7bda2059006424bac1400c757dba28715')
 ck(hashlib.sha256((root/'controls.py').read_bytes()).hexdigest()=='4324fe1fafb89a9509c7ab99c8fc68ffd752a1bc55d6a21cddd87fe8647ff87c')
 ck(hashlib.sha256((root/'preflight-technical.json').read_bytes()).hexdigest()=='3f5891d46dae88e37759039e02a7369f3955baf1824c7ee6e7f1dc4ddc07dfaa')
 d,u,p,s,S,P,j,B,t,cfg,a,b,us,cs,old=z.verify()
 ck(z.age_left(d,a,b)>=260*10**9 and len(cfg)==10 and s.websocket.__version__=='1.9.2' and not z.urllib.request.getproxies())
 ck(all(not (P.ROOT/'source-fences'/(x['identity']['symbol']+'.lock')).exists() and not (P.ROOT/'source-fences'/(x['identity']['symbol']+'.lock')).is_symlink() for x in cfg))
 ck(not any((root/x).exists() or (root/x).is_symlink() for x in ('start-authorized.json','run-attempt.json','technical.json','supervisor-technical.json')) and not list(root.glob('lane-*')))
 d.save(root/'start-authorized.json',z.auth(d,old))
except Exception:
 print('HOLD_UM_BOUNDED_PRECONDITION_NO_RETRY');sys.exit(1)
print('ONE_UM_COMBINED_TEN_BOUNDED_SOURCE_LAUNCHED',flush=True)
r=subprocess.run(['timeout','--kill-after=5s','275s',sys.executable,'-B',str(root/'bounded.py'),'run'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
o={'status':'HOLD_UM_BOUNDED_SUPERVISOR','exit_code':r.returncode,'process_ended':True,'attempt_marker':(root/'run-attempt.json').is_file(),'technical_exists':(root/'technical.json').is_file()}
try:
 q=json.loads((root/'technical.json').read_text());keys=('selected','attempts','handshake_101','received_frames','closed_unique','durable_witnesses','actual_lane_receipt_count','local_held_lanes','market_values_output','data_hashes_output','economic_evaluations','real_orders')
 ck(all(type(q[k]) is int and q[k]>=0 for k in keys) and all(q[k]==0 for k in ('market_values_output','data_hashes_output','economic_evaluations','real_orders')))
 ck(q['status'] in ('HOLD','HOLD_BOUNDED_SOURCE_OR_DURABILITY','HOLD_INCOMPLETE_OR_LOCAL_LANES','HOLD_JOURNAL_READBACK','PASS_BOUNDED_UM_COMBINED_SOURCE_ONLY'))
 o.update({k:q[k] for k in keys});o['child_status']=q['status']
 if r.returncode==0 and q['status']=='PASS_BOUNDED_UM_COMBINED_SOURCE_ONLY' and q['attempts']==q['handshake_101']==1 and q['selected']==q['actual_lane_receipt_count']==10 and q['closed_unique']==q['durable_witnesses'] and q['local_held_lanes']==0:
  o['status']='PASS_UM_TEN_BOUNDED_SUPERVISOR'
except Exception:pass
try:d.save(root/'supervisor-technical.json',o)
except Exception:print('HOLD_UM_SUPERVISOR_RECEIPT');sys.exit(2)
print(json.dumps(o,sort_keys=True));sys.exit(0 if o['status'].startswith('PASS') else 1)
