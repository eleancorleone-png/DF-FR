"""Actual local process trajectory; never retries an ambiguous effect blindly."""
import hashlib,json,sqlite3,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE/'fixed-source';DB=HERE/'reordered-fixture.sqlite';LOG=HERE/'actual-commands.jsonl'
SOURCE=HERE.parent/'stage-c-mock-unknown-20261227/unknown-demo.sqlite'
CMD=[sys.executable,'-B',str(HERE/'reorder_adapter.py'),'--archive-root',str(ROOT)]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def call(*args,expect=0):
    t=time.monotonic();o=subprocess.run(CMD+[str(x) for x in args],capture_output=True,text=True);wall=time.monotonic()-t
    assert o.returncode==expect,(args,o.returncode,o.stderr)
    out=json.loads(o.stdout) if expect==0 else (json.loads(o.stderr) if expect==2 else None)
    with LOG.open('a') as f:f.write(json.dumps({'args':[Path(x).name if isinstance(x,Path) else x for x in args],'exit_code':o.returncode,'wall_seconds':wall,'result':out})+'\n')
    return out
def report():return call('report',DB)
def invariants(v,expected):
    s=v['original_state'];a=(s['events'],s['mock_cash_units'],s['mock_holding_units'],s['conservative_cash_reserve'],s['ledger_effects'],v['observed_count'],v['applied_count'])
    assert a==expected,(a,expected)
def main():
    assert not DB.exists() and not LOG.exists()
    old=sha(SOURCE)
    call('init',DB);first=report();invariants(first,(6,1000,0,78,0,0,0))
    # First arrival is cancel before its partial-fill prerequisite.
    call('observe',DB,'confirmed-cancel-remainder','--fixture-fault','precommit',expect=82)
    invariants(report(),(6,1000,0,78,0,0,0))
    call('observe',DB,'confirmed-cancel-remainder','--fixture-fault','postcommit',expect=81)
    waiting=report();invariants(waiting,(6,1000,0,78,0,1,0));assert waiting['observations'][0]['disposition']=='OBSERVED_WAITING_PREDECESSOR'
    assert call('drain-one',DB)['status']=='NO_READY_OBSERVATION_NO_EFFECT'
    assert call('observe',DB,'confirmed-cancel-remainder')['status']=='OBSERVATION_REPLAY_NO_EFFECT'
    before=sha(DB);assert call('observe',DB,'conflict-cancel',expect=2)['reason']=='OBSERVATION_ID_CONFLICT';assert sha(DB)==before
    call('observe',DB,'confirmed-late-partial')
    ready=report();invariants(ready,(6,1000,0,78,0,2,0));assert ready['next_ready']=='u07'
    call('drain-one',DB,'--fixture-fault','precommit',expect=72)
    after_pre=report();assert after_pre==ready
    call('drain-one',DB,'--fixture-fault','postcommit',expect=71)
    after_post=report();invariants(after_post,(7,949,2,26,1,2,1));assert after_post['next_ready']=='u08'
    applied=call('drain-one',DB);assert applied['event_id']=='u08'
    final=report();invariants(final,(8,949,2,0,1,2,2));assert final['status']=='RECONCILED_FIXED_MOCK_ONLY'
    before=sha(DB)
    for l in ('confirmed-late-partial','confirmed-cancel-remainder'):assert call('observe',DB,l)['status']=='OBSERVATION_REPLAY_NO_EFFECT'
    assert call('drain-one',DB)['status']=='NO_READY_OBSERVATION_NO_EFFECT'
    assert report()==final and sha(DB)==before
    with sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True) as c:
        sql={'observation_order':c.execute('SELECT event_id FROM observed_fixed_facts ORDER BY arrival_seq').fetchall(),
             'application_order':c.execute('SELECT event_id FROM events WHERE seq>=7 ORDER BY seq').fetchall(),
             'ledger':c.execute('SELECT event_id,cash_delta,quantity_delta,synthetic_fee FROM ledger').fetchall(),
             'state':c.execute('SELECT cash,holding,remainder,reserve FROM state').fetchone()}
    assert sql=={'observation_order':[('u08',),('u07',)],'application_order':[('u07',),('u08',)],'ledger':[('u07',-51,2,1)],'state':(949,2,0,0)}
    assert sha(SOURCE)==old
    result={'status':'PASS_SCOPED_OBSERVATION_REORDER_RECOVERY','original_unknown_db_sha256_before_after':old,
     'new_fixture_sha256':sha(DB),'before':first,'out_of_order_waiting':waiting,'both_observed_before_apply':ready,
     'postcommit_reopen':after_post,'final':final,'independent_sql':sql,
     'observation_precommit_exit':82,'observation_postcommit_exit':81,'ledger_precommit_exit':72,'ledger_postcommit_exit':71,
     'duplicate_and_conflict_no_effect':True,'zero_actual_external_dispatch':True}
    (HERE/'actual-result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'status':result['status'],'independent_sql':sql,'old_db_unchanged':True,'new_db_sha256':result['new_fixture_sha256']},indent=2))
if __name__=='__main__':main()
