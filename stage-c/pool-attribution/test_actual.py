"""Actual one isolated pure synthetic attribution fixture; no historical lifecycle rerun."""
import argparse,hashlib,json,sqlite3,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);a=p.parse_args()
W=a.workspace.resolve();D=Path(__file__).resolve().parent;db=D/'attribution.sqlite';assert not db.exists()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
h=lambda b:hashlib.sha256(b).hexdigest()
old_core=W/'stage-c-packaged-observer-20261227/package/src/df_fr_c'
old_db=[W/'stage-c-mock-20261227/c_mock_demo.sqlite',W/'stage-c-mock-unknown-20261227/unknown-demo.sqlite',W/'stage-c-ledger-binding-20261227/bound-demo.sqlite',W/'stage-c-execution-effect-profile-20261227/effect-private.sqlite',W/'stage-c-unknown-exact-effect-20261227/unknown-effect.sqlite']
oldhash={x.name:sha(x) for x in old_db};oldcore={x.name:sha(x) for x in old_core.glob('*.py')}
assert oldhash['unknown-effect.sqlite']=='a9492038d438fce0065fbbb37c90cf1ce845081a3ca1927366138477268e39b3'
calls=[];checks=[]
def check(k,v):assert v,k;checks.append(k)
def cmd(label,*args,exit=0):
    r=subprocess.run([sys.executable,'-B','-m','df_fr_c.pool_attribution',*map(str,args)],cwd=D,capture_output=True,timeout=30)
    v=json.loads(r.stdout);calls.append({'label':label,'exit':r.returncode,'stdout_sha256':h(r.stdout),'result':v,'stderr_present':bool(r.stderr)})
    check(label+' exit',r.returncode==exit and type(v) is dict);return v
def step(label):return cmd(label,'step',db,label)
def read(label,expected):
    q=cmd(label,'reconcile',db)
    keys=('source_facts','ledger_events','posting_rows','cash','holding','pool_reserve','pool_available','fee','current_version','external_unknown')
    check(label+' literal pool',tuple(q[k] for k in keys)==expected and q['real_orders']==0 and q['real_funds'] is False and q['external_dispatches']==0 and q['new_risk_authorized'] is False and q['balanced_by_unit']=={'PAPER':0,'COUPON':0,'STAMP':0})
    check(label+' pool sum once',sum(v['reserve'] for v in q['responsibility'].values())==q['pool_reserve'] and q['cash']-q['pool_reserve']==q['pool_available'] and sum(v['holding'] for v in q['responsibility'].values())==q['holding'] and sum(v['fee'] for v in q['responsibility'].values())==q['fee'])
    return q
def resp(q,k,v):check('responsibility '+k+str(v),tuple(q['responsibility'][k][z] for z in ('holding','remaining','principal','fee','reserve'))==v)
cmd('init','init',db);step('opening');step('v1-reserve');step('v1-partial')
x=read('before_v2',(3,2,9,949,2,26,923,1,'A:v1',False));resp(x,'A:v1',(2,1,50,1,26))
step('activate-v2')
y=read('after_v2',(4,2,9,949,2,26,923,1,'A:v2',False));check('old version unchanged by upgrade',x['responsibility']==y['responsibility'])
step('v2-reserve')
z=read('shared_pool',(5,2,9,949,2,78,871,1,'A:v2',False));resp(z,'A:v1',(2,1,50,1,26));resp(z,'A:v2',(0,2,0,0,52))
step('owner-confirmed')
o=read('external_owner',(6,3,14,923,3,78,845,2,'A:v2',False));resp(o,'OWNER_EXTERNAL',(1,0,25,1,0));check('external fact not assigned strategy',all(o['responsibility'][k]==z['responsibility'][k] for k in ('A:v1','A:v2')))
before=sha(db)
q=cmd('duplicate_owner','step',db,'owner-confirmed')
check('owner replay once',q['status']=='REPLAY_NO_NEW_EFFECT' and sha(db)==before)
cmd('conflict_reattribution','step',db,'conflict-owner',exit=2);check('no retroactive owner-as-strategy overwrite',sha(db)==before)
q=step('global-risk-probe')
check('local capacity cannot override account',q['status']=='REFUSED_ACCOUNT_AGGREGATE_RISK' and q['local_numeric']=='ACCEPTED_MOCK' and q['account_numeric']=='REFUSED_FIXTURE_EXPOSURE')
step('external-unknown')
u=read('unconfirmed_external',(8,3,14,923,3,78,845,2,'A:v2',True));check('unknown fact no phantom quantity or posting',u['new_risk_status']=='HOLD_UNKNOWN_EXTERNAL' and u['responsibility']==o['responsibility'])
step('unknown-fee')
f=read('confirmed_fee_while_hold',(9,4,16,921,3,78,843,4,'A:v2',True));resp(f,'UNKNOWN_ATTRIBUTION',(0,0,0,2,0))
check('confirmed fee no invented strategy',all(f['responsibility'][k]==o['responsibility'][k] for k in ('A:v1','A:v2','OWNER_EXTERNAL')) and f['new_risk_status']=='HOLD_UNKNOWN_EXTERNAL')
final=sha(db);q=cmd('duplicate_unknown_fee','step',db,'unknown-fee');check('fee replay once',q['status']=='REPLAY_NO_NEW_EFFECT' and sha(db)==final)
with sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True) as s:
    s.execute('PRAGMA query_only=ON')
    ids=[list(r) for r in s.execute('SELECT source_id,linked_event FROM source_facts ORDER BY seq')]
    fields=[list(r) for r in s.execute('SELECT event_id,ordinal,mock_account,unit,delta FROM postings ORDER BY event_id,ordinal')]
    links=[(json.loads(body)['target_event'],json.loads(body)['target_sha256'],eid,d) for body,eid,d in s.execute('SELECT f.payload,e.event_id,e.payload_sha256 FROM source_facts f JOIN events e ON e.event_id=f.linked_event ORDER BY f.seq')]
    sources=[{'source_id':sid,'hash':d,'payload':json.loads(body),'receipt':json.loads(rec),'linked_event':link} for sid,d,body,rec,link in s.execute('SELECT source_id,payload_sha256,payload,receipt,linked_event FROM source_facts ORDER BY seq')]
    balances=[list(r) for r in s.execute("SELECT mock_account,unit,amount FROM balances WHERE amount!=0 ORDER BY mock_account,unit")]
    integrity=s.execute('PRAGMA integrity_check').fetchone()[0];fk=s.execute('PRAGMA foreign_key_check').fetchall();tables=[r[0] for r in s.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
check('literal links',ids==[['A01','L01'],['A02',None],['A03','L02'],['A04',None],['A05',None],['A06','L03'],['A07',None],['A08',None],['A09','L04']])
check('literal postings',fields==[['L01',0,'origin','PAPER',-1000],['L01',1,'wallet','PAPER',1000],['L01',2,'origin','COUPON',-6],['L01',3,'storage','COUPON',6],['L02',0,'storage','COUPON',-2],['L02',1,'wallet','COUPON',2],['L02',2,'wallet','PAPER',-51],['L02',3,'storage','PAPER',50],['L02',4,'fee-sink','PAPER',1],['L03',0,'storage','COUPON',-1],['L03',1,'wallet','COUPON',1],['L03',2,'wallet','PAPER',-26],['L03',3,'storage','PAPER',25],['L03',4,'fee-sink','PAPER',1],['L04',0,'wallet','PAPER',-2],['L04',1,'fee-sink','PAPER',2]])
check('literal balances',balances==[['fee-sink','PAPER',4],['origin','COUPON',-6],['origin','PAPER',-1000],['storage','COUPON',3],['storage','PAPER',75],['wallet','COUPON',3],['wallet','PAPER',921]])
check('exact source link hashes',len(links)==4 and all(a==b and x==y for a,x,b,y in links))
check('same four original table types',tables==['balances','events','postings','source_facts'] and integrity=='ok' and not fk)
check('all old and new DB read-only integrity',oldhash=={x.name:sha(x) for x in old_db} and oldcore=={x.name:sha(x) for x in old_core.glob('*.py')} and sha(db)==final)
print(json.dumps({'status':'PASS_SCOPED_FIXED_ARTIFICIAL_POOL_ATTRIBUTION','calls':calls,'checks':checks,'source_facts':sources,'postings':fields,'links':ids,'link_hashes':links,'balances':balances,'actual_db_sha256':final,'original_db_hashes':oldhash,'original_core_hashes':oldcore,'originals_unchanged':True,'foreign_key_errors':len(fk),'integrity':integrity,'tables':tables,'new_fixture_runs':1,'old_lifecycle_runs':0,'real_orders':0,'real_funds':False,'external_dispatches':0},sort_keys=True,indent=2))
