import json,subprocess,sys,sqlite3
from pathlib import Path
from dynamic_gate import Q,Q2,sha
ROOT=Path(__file__).resolve().parent
def call(case,action,obj=None,fault='none',code=0):
    cmd=[sys.executable,'-B',str(ROOT/'dynamic_gate.py'),str(case),action,'--fault',fault]
    if obj is not None:cmd+=['--json',json.dumps(obj)]
    p=subprocess.run(cmd,capture_output=True,text=True,cwd=ROOT)
    assert p.returncode==code,(p.returncode,p.stdout,p.stderr)
    return json.loads(p.stdout) if p.stdout else None
def target(n,q,desired):
    return {'scope':'SYNTHETIC_TARGET_ONLY','strategy':q['strategy'],'version':q['version'],'account':q['account'],'source':q['source'],'qualification_sha':sha(q),'tick':n,'target_ticks':desired}
def report(n,i,qty,side):
    return {'scope':'SYNTHETIC_CONFIRMED_FIXTURE_FACT','source':'SYNTHETIC_TEST_SOURCE','report_id':'R-'+str(n),'intent_id':i['intent_id'],'side':side,'qty_ticks':qty,'price_paper_ticks':25,'fee_paper_ticks':1}
case=ROOT/'case-author';s=call(case,'init');assert s['cash']==1000 and s['holding']==0
t=target(1,Q,2)
for bad in ({**t,'scope':'REAL'},{**t,'version':2},{**t,'account':'WRONG'},{**t,'source':'WRONG'},{**t,'qualification_sha':'RESEARCH_ONLY'},{**t,'target_ticks':7},{**t,'target_ticks':True},{**t,'api_key':'SYNTHETIC_CONTROL'}):call(case,'target',bad,code=2)
assert call(case,'inspect')==s
# Interrupted intent before commit cannot produce partial authority.
assert call(case,'target',t,fault='precommit',code=72) is None and call(case,'recover')==s
i=call(case,'target',t);assert i['delta']==2
call(case,'export');(case/'intent-01.json').unlink()
call(case,'target',{**t,'target_ticks':3},code=2)
call(case,'target',target(2,Q2,4),code=2)
assert call(case,'target',t)['status']=='REPLAY_IDENTICAL_NO_NEW_EFFECT'
r=report(1,i,2,'BUY');call(case,'report',{**r,'qty_ticks':1},code=2);call(case,'report',{**r,'scope':'REAL'},code=2)
before=call(case,'inspect')
# Interrupted economic effect: source and ledger must roll back together.
assert call(case,'report',r,fault='precommit',code=72) is None and call(case,'recover')==before
assert call(case,'report',r,fault='postcommit',code=71) is None
s=call(case,'recover');assert s['cash']==949 and s['holding']==2 and s['ledger_events']==3
assert call(case,'report',r)==s;call(case,'report',{**r,'fee_paper_ticks':2},code=2)
i=call(case,'target',target(2,Q2,4));assert i['delta']==2
s=call(case,'report',report(2,i,2,'BUY'));assert s['cash']==898 and s['holding']==4
i=call(case,'target',target(3,Q,1));assert i['delta']==-3
s=call(case,'report',report(3,i,3,'SELL'));assert s['cash']==972 and s['holding']==1
t=target(4,Q,1);i=call(case,'target',t);assert i['status']=='NO_OP'
call(case,'export');(case/'intent-04.json').unlink()
call(case,'target',{**t,'target_ticks':2},code=2)
assert call(case,'target',t)['status']=='REPLAY_IDENTICAL_NO_NEW_EFFECT'
s=call(case,'inspect');assert s['ledger_events']==5 and s['decisions']==4
i=call(case,'target',target(5,Q2,0));assert i['delta']==-1
assert call(case,'pause')['status']=='PAUSED_NEW_ADMISSION_ONLY'
call(case,'export');(case/'paused.json').unlink()
call(case,'target',target(6,Q,1),code=2)
s=call(case,'report',report(5,i,1,'SELL'));assert s['cash']==996 and s['holding']==0 and s['fees']==4 and s['ledger_events']==6 and s['paused']
call(case,'target',target(6,Q,1),code=2)
assert call(case,'recover')==s
# Isolated actual DB corruption tests; no original DB touched. Single source tail/marker cannot disappear undetected.
for n,kind in enumerate(('pending','noop','pause','checkpoint','payload')):
    c=ROOT/('case-corrupt-'+kind);call(c,'init')
    if kind=='pause':call(c,'pause')
    else:call(c,'target',target(1,Q,0 if kind=='noop' else 2))
    with sqlite3.connect(c/'mock.sqlite') as db:
        if kind=='checkpoint':db.execute('DELETE FROM authority_checkpoint')
        elif kind=='payload':db.execute("UPDATE source_facts SET payload='{}' WHERE seq=(SELECT MAX(seq) FROM source_facts)")
        else:db.execute('DELETE FROM source_facts WHERE seq=(SELECT MAX(seq) FROM source_facts)')
    call(c,'inspect',code=2);call(c,'target',target(1,Q,3),code=2);call(c,'recover',code=2)
rec={'status':'PASS_DYNAMIC_TARGET_R1_DURABLE_AUTHORITY_AUTHOR','distinct_strategy_versions':2,'targets':5,'buy_reports':2,'sell_reports':2,'no_op':1,'zero_target':1,'ledger_events':6,'invalid_target_rejected':8,'projection_deletion_controls':3,'single_db_corruption_cases':5,'precommit_faults_rolled_back':2,'postcommit_lost_response_reconciled':True,'replay_no_effect':True,'pause_blocks_admission_allows_report':True,'real_orders':0,'external_dispatches':0,'actual_qualification':'NOT_RUN','matching':'NOT_RUN_INJECTED_SYNTHETIC_FACTS_ONLY'}
with (ROOT/'technical.json').open('x') as f:json.dump(rec,f,sort_keys=True)
print(json.dumps(rec,sort_keys=True))

