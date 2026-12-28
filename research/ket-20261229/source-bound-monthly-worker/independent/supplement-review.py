import sys,hashlib,json,sqlite3
from pathlib import Path
root=Path(sys.argv[1]); p=root/'ket-sourcebound-release-r2/actual-run'; prior=Path(sys.argv[2]); out=[];errors=[]
def sha(b):return hashlib.sha256(b).hexdigest()
def ck(k,x):
 out.append(k)
 if not x:errors.append(k)
def read(q):return json.loads(q.read_bytes())
try:
 ck('initial_script_pin',sha((prior/'review.py').read_bytes())=='b5c3f7a41429b94fa73a6b21fe77fa5a4ed533b4e56be43fcd076ab375d0f121')
 ck('initial_hold_pin',sha((prior/'receipt.json').read_bytes())=='e6dce6c57d75dbfa1849b92d6cfe369fdf68d945797def9ae80606476682c775')
 ck('initial_hold_actual',read(prior/'receipt.json')=={'status':'HOLD_EXCEPTION','checks':333,'mismatches':[]})
 r=read(p/'receipt.json'); a=read(p/'admission.json'); db=p/'tasks.sqlite'; h=sha(db.read_bytes())
 ck('actual_receipt_pin',sha((p/'receipt.json').read_bytes())=='66f3f5025edc7d600605134494a6ebb6f0dddf395cc204a30a971aa72f581c76')
 ck('admission_envelope',set(a)=={'first','duplicate','lock_sha256'})
 ck('admission_lock_pin',sha((p/'pre-main-lock.json').read_bytes())==a['lock_sha256']==r['lock_sha256'])
 ck('admission_status',a['first']['status']=='ADMITTED' and a['duplicate']['status']=='ALREADY_ADMITTED')
 ck('admission_spec',a['first']['spec_sha256']==a['duplicate']['spec_sha256']==r['spec_sha256'])
 ck('admission_no_orders',a['first']['real_orders']==a['duplicate']['real_orders']==0)
 ck('db_pin',h==r['private_db_sha256']=='347fad005531955bc7f3e2cc1007c8d6e589ba6e7185b57ba6d2626b489bd66e')
 c=sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True)
 task=c.execute('select task_key,spec_sha,state from tasks').fetchone()
 claim=c.execute('select task_key,generation,claim_state from fixture_worker_claims').fetchone()
 ck('admission_task',a['first']['task_key']==a['duplicate']['task_key']==task[0]==claim[0])
 ck('durable_final',task[1:]==(r['spec_sha256'],'COMPLETED') and claim[1:]==(1,'COMMITTED'));c.close()
 ck('db_unchanged',sha(db.read_bytes())==h)
 ck('panel_unchanged',sha((root/'ket03-run/panel-private.json').read_bytes())==r['profile']['panel_sha256'])
 ck('target_unchanged',sha((root/'ket-target-run/strict-targets-private.json').read_bytes())==r['profile']['target_file_sha256'])
 ck('r1_named_actual_dir_absent',not (root/'ket-sourcebound-release-r1/actual-run').exists())
 print(json.dumps({'status':'PASS_LIMITED_TERMINAL_SUPPLEMENT' if not errors else 'HOLD_MISMATCH','initial_status':'HOLD_EXCEPTION','initial_completed_checks':333,'initial_mismatches':0,'initial_failure':'Independent reviewer terminal parser expected admit/repeat; actual envelope is first/duplicate.','supplement_checks':len(out),'supplement_mismatches':errors,'combined_completed_checks':333+len(out),'db_sha256':h,'scope':'Read-only terminal metadata supplement only; no rerun of initial mathematical check, scorer, Worker or admission. Initial HOLD is retained and not overwritten.'},sort_keys=True))
except Exception:
 print(json.dumps({'status':'HOLD_SUPPLEMENT_EXCEPTION','supplement_checks':len(out),'errors':errors}));sys.exit(1)
sys.exit(bool(errors))

