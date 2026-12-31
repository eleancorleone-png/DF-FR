import hashlib,json,subprocess,sys
from pathlib import Path
from target_gate import TARGET,CONTROL
root=Path(__file__).resolve().parent
case=root/'case-author'
assert not case.exists()
def call(action,**args):
    cmd=[sys.executable,'-B',str(root/'target_gate.py'),str(case),action]
    for k,v in args.items():cmd+=['--'+k.replace('_','-'),json.dumps(v)]
    p=subprocess.run(cmd,capture_output=True,text=True,cwd=root)
    assert p.stdout, p.stderr
    return p.returncode,json.loads(p.stdout)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert call('init')[0]==0
db=case/'mock.sqlite'; before=digest(db)
for args in ({'control_json':{**CONTROL,'paused':True}},{'control_json':{**CONTROL,'mode':'REAL'}},
             {'control_json':{**CONTROL,'allow':False}},{'target_json':{**TARGET,'version':'2'}},
             {'target_json':{**TARGET,'target_ticks':4}},{'control_json':{**CONTROL,'api_key':'SYNTHETIC_DENIAL_TEST'}},
             {'target_json':{**TARGET,'account':'OTHER'}},{'target_json':{**TARGET,'target_ticks':True}}):
    assert call('run',**args)[0]==2;assert digest(db)==before;assert not (case/'intent.json').exists()
rc,hold=call('fault');assert rc==0 and hold=={'status':'HOLD_LOCAL_RESPONSE_LOST','source_facts':5,'reserve':26,'real_orders':0}
assert call('run',control_json={**CONTROL,'paused':True})[0]==2
rc,result=call('run');assert rc==0 and result['source_facts']==7 and result['ledger_events']==2 and result['cash']==949 and result['holding']==2 and result['reserve']==0 and result['fees']==1
end=digest(db);assert call('run')==(0,result) and digest(db)==end
intent=case/'intent.json';intent.write_text('{}')
assert call('run')[0]==2 and digest(db)==end
receipt={'status':'PASS_FIXED_MOCK_GATE_AUTHOR','negative_cases_before_intent':8,'paused_resume_denied':True,'lost_response_reconciled':True,
         'replay_identical':True,'tamper_denied':True,'source_facts':7,'ledger_events':2,'posting_rows':result['posting_rows'],
         'real_orders':0,'external_dispatches':0,'actual_execution':'NOT_RUN','fixture_scope_only':True}
with (root/'technical.json').open('x') as f:json.dump(receipt,f,sort_keys=True)
print(json.dumps(receipt,sort_keys=True))

