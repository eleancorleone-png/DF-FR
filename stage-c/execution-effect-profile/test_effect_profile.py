"""One new artificial path, read-only old-profile compatibility; no old experiment rerun."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser()
    for n in ('old-root','old-ledger','old-bound','new-db'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();here=Path(__file__).resolve().parent
    db=a.new_db.resolve();assert not db.exists()
    tracked=[a.old_ledger,a.old_bound,*[a.old_root/n for n in ('mock_contract.py','ledger_mock.py','ledger_oracle.py','bound_ledger.py')],
             *[here/n for n in ('mock_contract.py','ledger_mock.py','ledger_oracle.py','bound_ledger.py','effect_oracle.py','effect_profile.py')]]
    before={x.name+':'+str(i):sha(x) for i,x in enumerate(tracked)}
    checks=[];calls=[]
    def check(name,ok):
        assert ok,name
        checks.append(name)
    def call(label,*args,expected=0):
        r=subprocess.run([sys.executable,'-B',str(here/'effect_profile.py'),*map(str,args)],capture_output=True,timeout=20)
        assert not r.stderr
        value=json.loads(r.stdout);calls.append({'label':label,'exit':r.returncode,'result':value})
        check(label+': expected response and no real orders',r.returncode==expected and value['real_orders']==0)
        return value
    def read(label,expected_cash,expected_holding,expected_remaining,expected_reserve,expected_facts,expected_events,expected_postings,expected_fee):
        v=call(label,'reconcile',db)
        check(label+': exact independent state',(v['cash_paper_ticks'],v['holding_coupon_ticks'],v['remaining_coupon_ticks'],v['reserve_paper_ticks'],
              v['source_facts'],v['ledger_events'],v['posting_rows'],v['fee_paper_ticks'])==
              (expected_cash,expected_holding,expected_remaining,expected_reserve,expected_facts,expected_events,expected_postings,expected_fee) and
              v['available_paper_ticks']==expected_cash-expected_reserve and v['balanced_by_unit']=={'COUPON':0,'PAPER':0,'STAMP':0})
        return v
    call('new-profile-init','init',db)
    call('opening-source','step',db,'opening')
    read('opening-readback',1000,0,0,0,1,1,4,0)
    admitted=call('risk-admit','step',db,'admit')
    check('actual same-unit risk admission and reserve',admitted['status']=='ACCEPTED_MOCK' and admitted['reserve_paper_ticks']==78)
    read('admitted-readback',1000,0,3,78,2,1,4,0)
    refused=call('risk-over-limit','step',db,'over-limit')
    check('risk denied before any ledger effect',refused['status']=='REFUSED_FIXTURE_EXPOSURE')
    read('denial-readback',1000,0,3,78,3,1,4,0)
    old=sha(db)
    aborted=call('partial-abort-control','step',db,'partial','--fixture-abort',expected=2)
    check('one transaction rolls back source and ledger',aborted['reason']=='FIXED_EFFECT_TEST_ABORT' and sha(db)==old)
    read('rollback-readback',1000,0,3,78,3,1,4,0)
    confirmed=call('partial-confirmed','step',db,'partial')
    check('confirmed fact links exact ledger event',confirmed['status']=='CONFIRMED_FIXED_PARTIAL_LINKED' and confirmed['linked_event']=='L02')
    read('partial-readback',949,2,1,26,4,2,9,1)
    old=sha(db)
    replay=call('partial-same-identity','step',db,'partial')
    check('same source receipt replay no write',replay['status']=='REPLAY_NO_NEW_EFFECT' and sha(db)==old)
    changed=call('partial-conflict','step',db,'conflict-partial',expected=2)
    check('conflict rejects without posting',changed['reason']=='MOCK_EVENT_ID_CONFLICT' and sha(db)==old)
    cancel=call('cancel-confirmed','step',db,'cancel')
    check('remaining reserve released without a new ledger event',cancel['status']=='CONFIRMED_FIXED_CANCEL_NO_EFFECT' and cancel['linked_event'] is None)
    final=read('final-reopen',949,2,0,0,5,2,9,1)
    old=sha(db)
    # Third-party-independent SQL read of source and posting relation; no candidate functions.
    con=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)
    try:
        con.execute('PRAGMA query_only=ON')
        links=con.execute('SELECT source_id,linked_event FROM source_facts ORDER BY seq').fetchall()
        effects=con.execute('SELECT mock_account,unit,delta FROM postings WHERE event_id=? ORDER BY ordinal',('L02',)).fetchall()
        bal=con.execute('SELECT mock_account,unit,amount FROM balances WHERE amount!=0 ORDER BY mock_account,unit').fetchall()
        equal=con.execute("SELECT count(*) FROM source_facts s JOIN events e ON e.event_id=s.linked_event WHERE json_extract(s.payload,'$.target_sha256')=e.payload_sha256").fetchone()[0]
        checks_db={'links':links,'partial_effects':effects,'nonzero_balances':bal,'matching_source_hashes':equal,
                   'application_id':con.execute('PRAGMA application_id').fetchone()[0],'integrity':con.execute('PRAGMA integrity_check').fetchone()[0]}
        check('literal independent SQL links and dimensioned effects',links==[('S01','L01'),('S02',None),('S03',None),('S04','L02'),('S05',None)] and
              effects==[('storage','COUPON',-2),('wallet','COUPON',2),('wallet','PAPER',-51),('storage','PAPER',50),('fee-sink','PAPER',1)] and equal==2 and
              checks_db['application_id']==0x44464345 and checks_db['integrity']=='ok')
    finally:con.close()
    check('separate actual reopen leaves final DB unchanged',sha(db)==old)
    # Existing default bound and ledger read-only reports must be byte-identical.
    for name,module,old_db in [('old-bound','bound_ledger',a.old_bound),('old-standalone','ledger_mock',a.old_ledger)]:
        expr=f"import json,sys,{module};from pathlib import Path;print(json.dumps({module}.reconcile(Path(sys.argv[1])),sort_keys=True))"
        vals=[]
        for root in [a.old_root.resolve(),here]:
            r=subprocess.run([sys.executable,'-B','-c',expr,str(old_db.resolve())],cwd=root,capture_output=True,timeout=20)
            assert r.returncode==0 and not r.stderr
            vals.append(r.stdout)
            calls.append({'label':name+('-legacy' if len(vals)==1 else '-candidate-readonly'),'exit':r.returncode,'stdout_sha256':hashlib.sha256(r.stdout).hexdigest()})
        check(name+': old default readonly byte parity',vals[0]==vals[1])
    wrong=call('wrong-old-application-identity','reconcile',a.old_bound.resolve(),expected=2)
    check('explicit new profile cannot open old app identity',wrong['reason']=='MOCK_DATABASE_IDENTITY_MISMATCH')
    check('all old DBs and fixed source bytes unchanged',before=={x.name+':'+str(i):sha(x) for i,x in enumerate(tracked)})
    print(json.dumps({'status':'PASS_SCOPED_FIXED_SYNTHETIC_RISK_EFFECT_LEDGER_PROFILE','checks':checks,'assertions':len(checks),'calls':calls,
                      'source_and_old_db_sha256':before,'private_new_fixture_sha256':old,'independent_sql':checks_db,'final':final,
                      'new_profiles_executed':1,'old_lifecycle_runs':0,'real_orders':0,'real_funds':False,'external_dispatches':0},sort_keys=True,indent=2))
if __name__=='__main__':main()
