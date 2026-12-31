import json,subprocess,sys,hashlib
from pathlib import Path
from dynamic_gate import Q,Q2,sha
ROOT=Path(__file__).resolve().parent
case=ROOT/'case-author';assert not case.exists()
def call(action,obj=None,fault=False,code=0):
    cmd=[sys.executable,'-B',str(ROOT/'dynamic_gate.py'),str(case),action]
    if obj is not None:cmd+=['--json',json.dumps(obj)]
    if fault:cmd+=['--fault-after-commit']
    p=subprocess.run(cmd,capture_output=True,text=True,cwd=ROOT)
    assert p.returncode==code,(p.returncode,p.stdout,p.stderr)
    return json.loads(p.stdout) if p.stdout else None
def target(n,q,desired):
    return {'scope':'SYNTHETIC_TARGET_ONLY','strategy':q['strategy'],'version':q['version'],'account':q['account'],'source':q['source'],'qualification_sha':sha(q),'tick':n,'target_ticks':desired}
def report(n,i,qty,side):
    return {'scope':'SYNTHETIC_CONFIRMED_FIXTURE_FACT','source':'SYNTHETIC_TEST_SOURCE','report_id':'R-'+str(n),'intent_id':i['intent_id'],'side':side,'qty_ticks':qty,'price_paper_ticks':25,'fee_paper_ticks':1}
s=call('init');assert s['cash']==1000 and s['holding']==0 and s['ledger_events']==2
t=target(1,Q,2)
bad=[{**t,'scope':'REAL'},{**t,'version':2},{**t,'account':'WRONG'},{**t,'source':'WRONG'},{**t,'qualification_sha':'RESEARCH_ONLY'},{**t,'target_ticks':7},{**t,'target_ticks':True},{**t,'api_key':'NOT_A_REAL_KEY'}]
for o in bad:call('target',o,code=2)
assert call('inspect')==s
i=call('target',t);assert i['delta']==2
assert call('target',t)['status']=='REPLAY_IDENTICAL_NO_NEW_EFFECT'
call('target',{**t,'target_ticks':3},code=2)
call('target',target(2,Q2,4),code=2)
r=report(1,i,2,'BUY');call('report',{**r,'qty_ticks':1},code=2);call('report',{**r,'scope':'REAL'},code=2)
assert call('report',r,fault=True,code=71) is None
s=call('recover');assert s['cash']==949 and s['holding']==2 and s['ledger_events']==3
assert call('report',r)==s;call('report',{**r,'fee_paper_ticks':2},code=2)
i=call('target',target(2,Q2,4));assert i['delta']==2
s=call('report',report(2,i,2,'BUY'));assert s['cash']==898 and s['holding']==4
i=call('target',target(3,Q,1));assert i['delta']==-3
s=call('report',report(3,i,3,'SELL'));assert s['cash']==972 and s['holding']==1
i=call('target',target(4,Q,1));assert i['status']=='NO_OP'
s=call('inspect');assert s['ledger_events']==5 and s['decisions']==4
i=call('target',target(5,Q2,0));assert i['delta']==-1
assert call('pause')['status']=='PAUSED_NEW_ADMISSION_ONLY'
call('target',target(6,Q,1),code=2)
s=call('report',report(5,i,1,'SELL'));assert s['cash']==996 and s['holding']==0 and s['fees']==4 and s['ledger_events']==6
call('target',target(6,Q,1),code=2)
assert call('recover')==s
rec={'status':'PASS_DYNAMIC_TARGET_SYNTHETIC_ADAPTER_AUTHOR','distinct_strategy_versions':2,'targets':5,'buy_reports':2,'sell_reports':2,'no_op':1,'zero_target':1,'ledger_events':6,'fees_ticks_synthetic':4,'real_orders':0,'external_dispatches':0,'invalid_target_rejected':len(bad),'unknown_blocks_new':True,'pause_blocks_admission_allows_report':True,'postcommit_lost_response_reconciled':True,'replay_no_effect':True,'actual_qualification':'NOT_RUN','matching':'NOT_RUN_INJECTED_SYNTHETIC_FACTS_ONLY'}
with (ROOT/'technical.json').open('x') as f:json.dump(rec,f,sort_keys=True)
print(json.dumps(rec,sort_keys=True))

