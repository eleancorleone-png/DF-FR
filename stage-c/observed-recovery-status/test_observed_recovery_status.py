"""Read existing completed artificial fixtures. Never run lifecycle or ledger mutation."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser()
    for n in ('legacy','candidate','archive-root','adapter','normal','unknown','bound','reordered'):p.add_argument('--'+n,required=True,type=Path)
    a=p.parse_args()
    tracked=[a.legacy,a.candidate,a.adapter,a.normal,a.unknown,a.bound,a.reordered,*sorted(a.archive_root.glob('*/*.py'))]
    before=[digest(x) for x in tracked]
    assert digest(a.reordered)=='f09c5adaf021126949c6baf2296f11a2266b14367f629a49a6a8b220f63ad794'
    calls=[];checks=[]
    def check(label,condition):
        assert condition,label
        checks.append(label)
    def read(label,script,unknown,adapter=None):
        cmd=[sys.executable,'-B',str(script),'--archive-root',str(a.archive_root),
             '--fixed-execution',str(a.normal),'--fixed-unknown',str(unknown),'--bound-artificial-ledger',str(a.bound)]
        if adapter is not None:cmd+=['--observed-recovery-adapter',str(adapter)]
        r=subprocess.run(cmd,capture_output=True,timeout=60)
        assert not r.stderr
        d=json.loads(r.stdout);calls.append({'label':label,'exit':r.returncode,'stdout_sha256':hashlib.sha256(r.stdout).hexdigest(),'result':d})
        check(label+': isolated', d['real_orders']==0 and d['real_funds'] is False and d['combined_account'] is False and d['recovery_authorized'] is False)
        return r.returncode,d,r.stdout
    def part(x):return x[1]['partitions']['fixed_unknown']
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp)
        actual=temp/'actual.sqlite'
        shutil.copyfile(a.reordered,actual)
        copy_hash=digest(actual)
        old=read('legacy-normal',a.legacy,a.unknown)
        normal=read('candidate-normal',a.candidate,a.unknown)
        check('legacy default output byte identical',old[0]==normal[0]==0 and old[2]==normal[2])
        default=read('candidate-observed-no-adapter',a.candidate,actual)
        check('observed table cannot silently bypass audit',default[0]==2 and part(default)['reason']=='OBSERVATION_RECONCILIATION_REQUIRED')
        good=read('candidate-observed-audit',a.candidate,actual,a.adapter)
        state=part(good)
        rr=state['observed_recovery']
        check('same committed lifecycle reconciled',good[0]==0 and state['status']=='CONSISTENT_SCOPED' and state['observations']['events']==8 and state['observations']['ledger_effects']==1 and state['observations']['mock_cash_units']==949 and state['observations']['mock_holding_units']==2 and state['observations']['conservative_cash_reserve']==0)
        check('independent observation and application order retained',rr['observed_count']==rr['applied_count']==2 and [v['event_id'] for v in rr['observations']]==['u08','u07'] and [v['fixed_application_seq'] for v in rr['observations']]==[8,7] and all(v['disposition']=='APPLIED_FROM_ORIGINAL_COMMIT' for v in rr['observations']) and rr['next_ready'] is None and rr['observation_at']=='UNKNOWN')
        check('actual read-only fixture unchanged',digest(actual)==copy_hash)
        bad=temp/'negative.sqlite'
        shutil.copyfile(actual,bad)
        # Only a dedicated negative copy: remove the last observation without
        # touching the original committed event or ledger. Do not fix/replay.
        with sqlite3.connect(bad) as db:db.execute("DELETE FROM observed_fixed_facts WHERE event_id='u07'")
        bad_hash=digest(bad)
        missed=read('old-observation-bypass',a.legacy,bad)
        check('actual old missed contradiction',missed[0]==0 and part(missed)['status']=='CONSISTENT_SCOPED')
        rejected=read('new-observation-audit-refusal',a.candidate,bad,a.adapter)
        check('contradiction fail closed',rejected[0]==2 and part(rejected)['reason']=='EXISTING_RECONCILIATION_REFUSED' and 'observations' not in part(rejected))
        check('contradiction does not contaminate other partitions',all(rejected[1]['partitions'][k]['status']=='CONSISTENT_SCOPED' for k in ('fixed_execution','bound_artificial_ledger')))
        check('no silent repair',digest(bad)==bad_hash)
        mismatch=read('explicit-observation-profile-ordinary-db',a.candidate,a.unknown,a.adapter)
        check('explicit observed profile cannot downgrade',mismatch[0]==2 and part(mismatch)['reason']=='OBSERVATION_STORE_REQUIRED')
        false_pin=temp/'wrong_adapter.py';false_pin.write_bytes(a.adapter.read_bytes()+b'\n# negative pin\n')
        invalid=read('wrong-adapter-pin',a.candidate,actual,false_pin)
        check('wrong adapter never executes',invalid[0]==2 and part(invalid)['reason']=='OBSERVATION_ADAPTER_PIN_MISMATCH')
    check('all fixed input sources and original DBs invariant',before==[digest(x) for x in tracked])
    print(json.dumps({'status':'PASS_SCOPED_READ_ONLY_C_OBSERVATION_INTEGRATION','assertions':len(checks),'checks':checks,'calls':calls,
                      'source_input_sha256':before,'reordered_existing_sha256':copy_hash,'negative_copy_sha256':bad_hash,
                      'new_mock_lifecycle_runs':0,'real_orders':0,'external_dispatches':0,'real_funds':False},indent=2,sort_keys=True))
if __name__=='__main__':main()
