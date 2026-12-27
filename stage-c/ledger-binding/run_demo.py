"""One new artificial binding demo, CLI only. No old fixture rerun."""
from pathlib import Path
import hashlib,json,subprocess,sys
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    root=Path(__file__).resolve().parent;db=root/'bound-demo.sqlite'
    cli=[sys.executable,'-B',str(root/'bound_ledger.py')]
    def run(*a):
        r=subprocess.run(cli+list(map(str,a)),capture_output=True,text=True,check=True,timeout=10)
        return json.loads(r.stdout)
    run('init',db)
    readings={}
    for label in ('opening-source','unknown-source','confirmed-source'):
        run('step',db,label);readings[label]=run('reconcile',db)
    prior=readings['unknown-source'];final=readings['confirmed-source']
    assert (prior['source_facts'],prior['ledger_events'],prior['posting_rows'],prior['unresolved_unknown_facts'])==(2,1,6,1)
    assert prior['balances']==readings['opening-source']['balances']
    assert (final['source_facts'],final['confirmed_links'],final['ledger_events'],final['posting_rows'],final['historical_unknown_facts'],final['unresolved_unknown_facts'])==(3,2,2,12,1,0)
    assert all(v==0 for v in final['balanced_by_unit'].values())
    before=h(db);assert run('step',db,'confirmed-source')['status']=='REPLAY_NO_NEW_EFFECT';assert h(db)==before
    out={'status':'PASS_SCOPED_ARTIFICIAL_MOCK_SOURCE_LEDGER_BINDING','observations':readings,
         'final_private_synthetic_demo_db_sha256':h(db),'duplicate_confirmation_no_effect':True,
         'scope':'Fixed source/receipt facts and artificial ledger in one local transaction, no actual external execution'}
    f=root/'binding-demo-actual.json';f.write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
    print(json.dumps({'status':out['status'],'final_source_facts':final['source_facts'],'confirmed_links':final['confirmed_links'],
                      'ledger_events':final['ledger_events'],'posting_rows':final['posting_rows'],'db_sha256':h(db)},sort_keys=True))
if __name__=='__main__':main()
