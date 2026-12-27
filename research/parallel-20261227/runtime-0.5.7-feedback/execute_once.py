"""Admit fixed engineering profile once; never rerun on failure/unknown."""
from pathlib import Path
import subprocess,json,hashlib,sqlite3,shutil,time,sys
HERE=Path(__file__).resolve().parent
CLI=HERE/'venv/bin/df-fr';FREEZE=json.loads((HERE/'protocol-freeze.json').read_bytes())
OLD=HERE.parent/'stage-b-research-family-20261227/family-engineering.sqlite'
DB=HERE/'feedback-engineering.sqlite'
LOG=HERE/'actual-commands.jsonl'
PIN=FREEZE['catalog_sha256'];PROFILE=FREEZE['profile_sha256'];ID=FREEZE['profile']['experiment_id']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def invoke(*args,expected=0,brief=False):
    t=time.monotonic();o=subprocess.run([str(CLI),*map(str,args)],capture_output=True,text=True);elapsed=time.monotonic()-t
    raw=o.stdout if o.returncode==0 else o.stderr
    try:j=json.loads(raw)
    except ValueError:j={'unparsed_output':True}
    logged={k:j[k] for k in ('status','reason','task_key','result_sha256','attempted','scanned','outcomes','catalog_release','catalog_sha256') if k in j}
    if not brief and all(k not in j for k in ('receipt','domains','profiles')):logged=j
    with LOG.open('a') as f:f.write(json.dumps({'args':list(map(str,args)),'exit_code':o.returncode,'wall_seconds':elapsed,'output_sha256':hashlib.sha256(raw.encode()).hexdigest(),'summary':logged})+'\n')
    if o.returncode!=expected:raise RuntimeError('COMMAND_FAILED_NO_RETRY')
    return j
def counts(p):
    with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True) as db:
        return {t:db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ('tasks','receipts','fixture_worker_claims','research_assets')}
def main():
    if DB.exists() or (HERE/'WORKER_ONCE_STARTED').exists() or LOG.exists():raise RuntimeError("RUN_ALREADY_STARTED")
    old_sha=sha(OLD);old_counts=counts(OLD)
    shutil.copyfile(OLD,DB)
    view=invoke('runtime-status',DB,brief=True)
    assert len(view['task_history'])==3 and all(t['state']=='COMPLETED' for t in view['task_history'])
    old_history=view['task_history']
    listed=invoke('research-catalog-list','--catalog-sha256',PIN)
    assert any(p['experiment_id']==ID and p['profile_sha256']==PROFILE for p in listed['profiles'])
    bad=invoke('research-catalog-submit',DB,ID,'--catalog-sha256',PIN,'--profile-sha256','0'*64,expected=2)
    assert bad['reason']=='CATALOG_PROFILE_PIN_MISMATCH' and counts(DB)==old_counts
    admitted=invoke('research-catalog-submit',DB,ID,'--catalog-sha256',PIN,'--profile-sha256',PROFILE)
    key=admitted['task_key'];assert admitted['status']=='ADMITTED'
    (HERE/'WORKER_ONCE_STARTED').write_text(key+'\n')
    run=invoke('worker-batch',DB,'mature-feedback-engineering','--max-tasks',1)
    assert run['attempted']==1 and len(run['outcomes'])==1 and run['outcomes'][0]['status']=='COMMITTED',run
    status=invoke('task-status',DB,key,brief=True);receipt=status['receipt']
    result=receipt['result'];(HERE/'feedback-result.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n')
    assert receipt['result_sha256']==hashlib.sha256(json.dumps(result,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    again=invoke('research-catalog-submit',DB,ID,'--catalog-sha256',PIN,'--profile-sha256',PROFILE)
    assert again['status']=='ALREADY_ADMITTED' and again['task_key']==key
    repeated=invoke('worker-batch',DB,'mature-feedback-engineering','--max-tasks',1)
    assert repeated['attempted']==0
    end=invoke('runtime-status',DB,brief=True)
    assert all(t in end['task_history'] for t in old_history)
    info=next(x for x in end['research_task_details'] if x['task_key']==key)
    assert info['classification']=='SYNTHETIC_MATURE_FEEDBACK_ENGINEERING_ONLY' and info['ura_binding']['status']=='ENGINEERING_ONLY_NO_URA_EVIDENCE_LINK' and info['esa_granted'] is False
    assert sha(OLD)==old_sha
    summary={'status':'PASS_ACTUAL_ONCE_LOCAL_ENGINEERING','task_key':key,'result_sha256':receipt['result_sha256'],
      'old_db_sha256_before_after':old_sha,'old_counts':old_counts,'new_counts':counts(DB),
      'old_history_exact':True,'new_projection_detail':info,'batch_first':run,'batch_repeat':repeated,
      'counters':result['resource_counters'],'maturity_schedule':[{'origin':x['origin_step'],'available':x['available_step'],'status':x['status']} for x in result['feedback'] if x['arm']=='knowledge'],
      'readout_sha256':sha(HERE/'feedback-result.json')}
    (HERE/'execute-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='new_projection_detail'},indent=2))
if __name__=='__main__':main()
