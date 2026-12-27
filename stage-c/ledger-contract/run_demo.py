"""Record one new fixed artificial ledger demo only, never previous fixture effects."""
from pathlib import Path
import json,hashlib
import ledger_mock as l
import mock_contract as c
from ledger_oracle import BALANCES

def h(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    root=Path(__file__).resolve().parent
    db=root/'artificial-ledger-demo.sqlite'
    l.init(db);snapshots={}
    for i,label in enumerate(('opening','allocation','reverse','replacement'),1):
        assert l.apply(db,label)=='ARTIFICIAL_LEDGER_APPENDED'
        v=l.reconcile(db);assert v['events']==i and v['postings']==i*6
        assert { (a,u):n for a,m in v['balances'].items() for u,n in m.items() if n }==BALANCES[i]
        snapshots[label]=v
    before=h(db);assert l.apply(db,'reverse')=='REPLAY_NO_NEW_EFFECT'
    for label,reason in [('repeat-reverse','ARTIFICIAL_ALREADY_REVERSED'),('wrong-target','ARTIFICIAL_REVERSE_TARGET'),('wrong-inverse','ARTIFICIAL_REVERSE_NOT_EXACT')]:
        try:l.apply(db,label);raise AssertionError('unexpected acceptance')
        except c.ContractError as exc:assert str(exc)==reason
    assert h(db)==before
    with c.transaction(db,c.LEDGER_APP) as conn:
        links=conn.execute('SELECT event_id,reverse_of FROM events ORDER BY seq').fetchall()
        assert links==[('L01',None),('L02',None),('L03','L02'),('L04',None)]
    out={'status':'PASS_SCOPED_ARTIFICIAL_MULTI_UNIT_LEDGER','scope':c.LEDGER_SCOPE,
         'unit_scales':l.SCALES,'snapshots':snapshots,'reversal_links':links,'read_only_final_db_sha256':h(db),
         'replay_no_new_effect':True,'second_reversal_wrong_target_wrong_inverse_refused':True,
         'final_database_unchanged_after_checks':True,'cross_unit_net_total':'NOT_COMPUTED',
         'real_orders':0,'real_funds':False,'external_dispatches':0}
    (root/'ledger-demo-actual.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
    print(json.dumps({'status':out['status'],'events':v['events'],'postings':v['postings'],'balanced_by_unit':v['balanced_by_unit'],'dbhash':out['read_only_final_db_sha256']}))
if __name__=='__main__':main()
