"""Run the fixed child once through installed CLI, with no automatic retry."""
from pathlib import Path
import subprocess,json,hashlib,sqlite3,shutil,time,tempfile
HERE=Path(__file__).resolve().parent
CLI=HERE/'venv/bin/df-fr';FREEZE=json.loads((HERE/'protocol-freeze.json').read_bytes())
OLD=HERE.parent/'stage-b-mature-feedback-engineering-20261227/feedback-engineering.sqlite'
DB=HERE/'feedback-child.sqlite';LOG=HERE/'actual-commands.jsonl'
PIN=FREEZE['catalog_sha256'];PROFILE=FREEZE['profile_sha256'];ID=FREEZE['profile']['experiment_id'];PARENT=FREEZE['profile']['parameters']['parent']['task_key']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def invoke(*args,expected=0):
    t=time.monotonic();o=subprocess.run([str(CLI),*map(str,args)],capture_output=True,text=True);elapsed=time.monotonic()-t
    raw=o.stdout if o.returncode==0 else o.stderr
    try:j=json.loads(raw)
    except ValueError:j={'unparsed_output':True}
    summary={k:j[k] for k in ('status','reason','task_key','result_sha256','attempted','scanned','outcomes','catalog_release','catalog_sha256') if k in j}
    with LOG.open('a') as f:f.write(json.dumps({'args':[Path(a).name if isinstance(a,Path) else str(a) for a in args],'exit_code':o.returncode,'wall_seconds':elapsed,'output_sha256':hashlib.sha256(raw.encode()).hexdigest(),'summary':summary})+'\n')
    if o.returncode!=expected:raise RuntimeError('COMMAND_FAILED_NO_RETRY')
    return j
def submit(path,pin=PROFILE,expected=0):return invoke('research-catalog-submit',path,ID,'--catalog-sha256',PIN,'--profile-sha256',pin,expected=expected)
def rows(p):
    with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True) as d:
        return {t:{r[0]:r for r in d.execute('SELECT * FROM '+t)} for t in ('tasks','receipts','fixture_worker_claims','research_assets')}
def main():
    if DB.exists() or (HERE/'WORKER_ONCE_STARTED').exists() or LOG.exists():raise RuntimeError('ALREADY_STARTED')
    old_sha=sha(OLD); prior=rows(OLD); assert len(prior['tasks'])==len(prior['receipts'])==len(prior['fixture_worker_claims'])==4
    shutil.copyfile(OLD,DB)
    pre=invoke('runtime-status',DB);assert len(pre['task_history'])==4 and all(x['state']=='COMPLETED' for x in pre['task_history'])
    listed=invoke('research-catalog-list','--catalog-sha256',PIN)
    assert any(x['experiment_id']==ID and x['profile_sha256']==PROFILE for x in listed['profiles'])
    bad=submit(DB,'0'*64,2);assert bad['reason']=='CATALOG_PROFILE_PIN_MISMATCH' and rows(DB)==prior
    # Real wrong-parent admission negative on independent disposable fixture copy, not another store.
    with tempfile.TemporaryDirectory() as d:
        test=Path(d)/'missing-parent.sqlite';shutil.copyfile(DB,test)
        with sqlite3.connect(test) as c:
            c.execute('PRAGMA foreign_keys=ON')
            c.execute('DELETE FROM receipts WHERE task_key=?',(PARENT,))
            c.execute('DELETE FROM fixture_worker_claims WHERE task_key=?',(PARENT,))
            c.execute('DELETE FROM tasks WHERE task_key=?',(PARENT,))
        h=sha(test)
        failed=submit(test,PROFILE,2);assert failed['reason']=='MATURE_FEEDBACK_PARENT_NOT_VERIFIED'
        assert sha(test)==h and len(rows(test)['tasks'])==3
    a=submit(DB);key=a['task_key'];assert a['status']=='ADMITTED'
    (HERE/'WORKER_ONCE_STARTED').write_text(key+'\n')
    run=invoke('worker-batch',DB,'mature-feedback-child','--max-tasks',1)
    assert run['attempted']==1 and len(run['outcomes'])==1 and run['outcomes'][0]['status']=='COMMITTED',run
    st=invoke('task-status',DB,key);receipt=st['receipt'];result=receipt['result']
    raw=json.dumps(result,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    assert hashlib.sha256(raw).hexdigest()==receipt['result_sha256']
    (HERE/'child-result.json').write_bytes(raw+b'\n')
    repeated=submit(DB);assert repeated['status']=='ALREADY_ADMITTED' and repeated['task_key']==key
    b=invoke('worker-batch',DB,'mature-feedback-child','--max-tasks',1);assert b['attempted']==0
    reopen=invoke('task-status',DB,key);assert reopen['receipt']==receipt
    post=invoke('runtime-status',DB);detail=next(x for x in post['research_task_details'] if x['task_key']==key)
    assert detail['classification']=='SYNTHETIC_MATURE_FEEDBACK_CHILD_ENGINEERING_ONLY' and detail['ura_binding']['status']=='ENGINEERING_ONLY_NO_URA_EVIDENCE_LINK'
    after=rows(DB);assert all(after[t][k]==v for t,m in prior.items() for k,v in m.items())
    assert tuple(len(after[t]) for t in ('tasks','receipts','fixture_worker_claims','research_assets'))==(5,5,5,0)
    assert sha(OLD)==old_sha
    out={'status':'PASS_ACTUAL_FIXED_CHILD_ONCE','child_task_key':key,'child_spec_sha256':a['spec_sha256'],'result_sha256':receipt['result_sha256'],
      'whole_receipt_sha256':hashlib.sha256(json.dumps(receipt,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
      'result_file_sha256':sha(HERE/'child-result.json'),'old_db_sha256_before_after':old_sha,'old_rows_exact':True,'old_counts':{k:len(v) for k,v in prior.items()},
      'new_counts':{k:len(v) for k,v in after.items()},'worker_first':run,'worker_repeat':b,'reopen_exact':True,
      'wrong_parent_admission_rejected_unchanged_temp_copy':True,'actual_counters':result['resource_counters'],'child_detail':detail}
    (HERE/'execute-summary.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps({k:v for k,v in out.items() if k!='child_detail'},indent=2))
if __name__=='__main__':main()
