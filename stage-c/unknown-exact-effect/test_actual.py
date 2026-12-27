"""Actual single fixed artificial composition, no original lifecycle execution."""
import argparse,hashlib,json,sqlite3,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);a=p.parse_args()
W=a.workspace.resolve();D=Path(__file__).resolve().parent;db=D/'unknown-effect.sqlite';assert not db.exists()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
h=lambda b:hashlib.sha256(b).hexdigest()
old_core=W/'stage-c-packaged-observer-20261227/package/src/df_fr_c'
old_db=[W/'stage-c-mock-20261227/c_mock_demo.sqlite',W/'stage-c-mock-unknown-20261227/unknown-demo.sqlite',W/'stage-c-ledger-binding-20261227/bound-demo.sqlite',W/'stage-c-execution-effect-profile-20261227/effect-private.sqlite']
oldhash={x.name:sha(x) for x in old_db};oldcore={x.name:sha(x) for x in old_core.glob('*.py')}
assert oldhash=={'c_mock_demo.sqlite':'64b6be71dab02f57fd0bc10495f69c5ed1e152286cfb94d53f7075da5cdce5a4','unknown-demo.sqlite':'e5a424b09b7bc818d66c148d1304f2da614a0dbe2c589e115e8483e3b0791158','bound-demo.sqlite':'0cdd2247aca502ec8c262d521304e9f322d96a38484e32fa7fbcf67242f8c0ee','effect-private.sqlite':'fea5aee7a6954ebe8b6ab123f0aebefb0a1b2698758e4505ae403c946ba2482d'}
calls=[];checks=[]
def check(k,v):
    assert v,k
    checks.append(k)
def cmd(label,*args,exit=0,empty=False,module='df_fr_c.unknown_effect'):
    r=subprocess.run([sys.executable,'-B','-m',module,*map(str,args)],cwd=D,capture_output=True,timeout=30)
    v=json.loads(r.stdout) if r.stdout else None
    calls.append({'label':label,'exit':r.returncode,'stdout_sha256':h(r.stdout),'result':v,'stderr_present':bool(r.stderr)})
    check(label+' exit',r.returncode==exit and (v is None if empty else type(v) is dict))
    return v
def step(label,*args,**kw):return cmd(label,'step',db,label,*args,**kw)
def read(label,expected):
    q=cmd(label,'reconcile',db)
    keys=('source_facts','ledger_events','posting_rows','cash','holding','remaining','reserve','available','fees','phase','unknown','historical_unknown_facts')
    check(label+' independent literals',tuple(q[k] for k in keys)==expected and q['real_orders']==0 and q['real_funds'] is False and q['external_dispatches']==0 and q['balanced_by_unit']=={'PAPER':0,'COUPON':0,'STAMP':0})
    return q
cmd('init','init',db);step('opening')
step('unknown-intent')
read('unknown_before_cancel',(2,1,4,1000,0,3,78,922,0,'UNKNOWN',True,1))
step('unknown-cancel')
q=step('risk-before');check('small numerical capacity still rejected',q['numeric_capacity']=='ACCEPTED_MOCK' and q['status']=='REFUSED_NEW_RISK_UNKNOWN')
read('cancel_ack_still_unknown',(4,1,4,1000,0,3,78,922,0,'UNKNOWN_CANCEL',True,2))
before=sha(db)
cmd('early_cancel_refused','step',db,'confirmed-cancel',exit=2)
check('early cancellation no bytes change',sha(db)==before)
step('late-partial','--fault','postcommit',exit=71,empty=True)
check('postcommit changed fixture bytes',sha(db)!=before)
hpost=sha(db)
read('reopen_after_exact_effect_ack_loss',(5,2,9,949,2,1,26,923,1,'PARTIAL_UNKNOWN_REMAINDER',True,2))
check('read-only reopened bytes unchanged',sha(db)==hpost)
q=cmd('replay_committed_late_partial','step',db,'late-partial')
check('replay committed once',q['status']=='REPLAY_NO_NEW_EFFECT' and sha(db)==hpost)
cmd('conflicting_identity','step',db,'conflict-partial',exit=2)
check('conflicting fact no change',sha(db)==hpost)
q=step('risk-after')
check('unknown remainder blocks added risk',q['numeric_capacity']=='ACCEPTED_MOCK' and q['status']=='REFUSED_NEW_RISK_UNKNOWN')
read('unknown_after_partial_risk',(6,2,9,949,2,1,26,923,1,'PARTIAL_UNKNOWN_REMAINDER',True,2))
step('confirmed-cancel')
read('final_confirmed_cancel',(7,2,9,949,2,0,0,949,1,'CONFIRMED_CANCELLED_REMAINDER',False,2))
final=sha(db)
with sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True) as s:
    s.execute('PRAGMA query_only=ON')
    ids=[list(r) for r in s.execute('SELECT source_id,linked_event FROM source_facts ORDER BY seq')]
    fields=[list(r) for r in s.execute('SELECT event_id,ordinal,mock_account,unit,delta FROM postings ORDER BY event_id,ordinal')]
    linkhash=[(json.loads(body)['target_event'],json.loads(body)['target_sha256'],eid,d) for body,eid,d in s.execute('SELECT f.payload,e.event_id,e.payload_sha256 FROM source_facts f JOIN events e ON e.event_id=f.linked_event ORDER BY f.seq')]
    integrity=s.execute('PRAGMA integrity_check').fetchone()[0];fk=s.execute('PRAGMA foreign_key_check').fetchall()
    app=s.execute('PRAGMA application_id').fetchone()[0]
    tables=[r[0] for r in s.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    sources=[{'source_id':sid,'hash':d,'payload':json.loads(body),'receipt':json.loads(rec),'linked_event':link} for sid,d,body,rec,link in s.execute('SELECT source_id,payload_sha256,payload,receipt,linked_event FROM source_facts ORDER BY seq')]
check('literal source links',ids==[['Q01','L01'],['Q02',None],['Q03',None],['Q04',None],['Q05','L02'],['Q06',None],['Q07',None]])
check('literal exact accounting postings',fields==[['L01',0,'origin','PAPER',-1000],['L01',1,'wallet','PAPER',1000],['L01',2,'origin','COUPON',-6],['L01',3,'storage','COUPON',6],['L02',0,'storage','COUPON',-2],['L02',1,'wallet','COUPON',2],['L02',2,'wallet','PAPER',-51],['L02',3,'storage','PAPER',50],['L02',4,'fee-sink','PAPER',1]])
check('source linked payload and hash',len(linkhash)==2 and all(a==b and u==v for a,u,b,v in linkhash))
check('only original four table schema',tables==['balances','events','postings','source_facts'] and app==0x44464355)
check('sql integrity',integrity=='ok' and not fk and sha(db)==final)
r=subprocess.run([str(W/'stage-c-packaged-observer-20261227/venv/bin/df-fr-c'),'reconcile',str(db)],capture_output=True,timeout=30)
v=json.loads(r.stdout);calls.append({'label':'old_installed_entry_refuses_new_identity','exit':r.returncode,'stdout_sha256':h(r.stdout),'result':v,'stderr_present':bool(r.stderr)})
check('old installed entry refuses new identity',r.returncode==2 and v['status']=='REFUSED')
cmd('new_entry_refuses_old_identity','reconcile',old_db[-1],exit=2)
check('unchanged original cores and fixtures',oldhash=={x.name:sha(x) for x in old_db} and oldcore=={x.name:sha(x) for x in old_core.glob('*.py')} and sha(db)==final)
print(json.dumps({'status':'PASS_SCOPED_UNKNOWN_EXACT_EFFECT_COMPOSITION','actual_calls':calls,'checks':checks,'source_facts':sources,'postings':fields,'source_links':ids,'linked_payload_hashes':linkhash,'database_sha256':final,'postcommit_sha256':hpost,'tables':tables,'integrity':integrity,'foreign_key_errors':len(fk),'original_db_hashes':oldhash,'original_core_hashes':oldcore,'originals_unchanged':True,'main_profile_runs':1,'old_lifecycle_runs':0,'real_orders':0,'real_funds':False,'external_dispatches':0},sort_keys=True,indent=2))
