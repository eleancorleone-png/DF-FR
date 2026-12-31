import observer as O
import json,sqlite3,time,tempfile,copy,os
from pathlib import Path
checks=0
def ok(x):
 global checks
 assert x
 checks+=1
def rejects(fn,why):
 try:fn()
 except ValueError as e:ok(str(e)==why)
 else:raise AssertionError(why)
raw="SOURCE='wss://data-stream.binance.vision:443/ws/syntheticusdt@kline_1m';SCOPE='ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY'"
url='wss://data-stream.binance.vision:443/ws/syntheticusdt@kline_1m'
prior={'status':'HOLD_SOURCE_FAILURE_NO_RETRY','connected':True,'connection_attempts':1,'driver':{'status':'HOLD_SOURCE_FAILURE_NO_RETRY','failure_category':'SOURCE_FAILURE','committed_closed':37,'journal':{'closed_unique_records':37,'persisted_commit_witnesses':37,'active_sessions':0,'hold_segments':0,'gap_segments':0,'sqlite_integrity_pass':True}}}
p={'prior_status':'HOLD_SOURCE_FAILURE_NO_RETRY','prior_closed':37,'prior_witnesses':37,'prior_cause':'UNKNOWN','prior_process_ended':True}
auth={'status':'OWNER_AUTHORIZED_SYNTHETIC_SPOT_RECOVERY_GENERATION_R2','source':url,'service_code_sha256':'fixture','prior':p,'new_generation':True}
b=O.source_authority(raw,auth,prior,'fixture')
ok(b['source']==url and b['identity']['symbol']=='SYNTHETICUSDT')
rejects(lambda:O.source_authority(raw,{**auth,'service_code_sha256':'other'},prior,'fixture'),'SOURCE_AUTH')
rejects(lambda:O.source_authority(raw,{**auth,'source':'wrong'},prior,'fixture'),'SOURCE_AUTH')
rejects(lambda:O.source_authority(raw,{**auth,'status':'OWNER_AUTHORIZED_SINGLE_EXACT_METADATA_SPOT_REFERENCE_SOURCE_ONLY'},prior,'fixture'),'SOURCE_AUTH')
rejects(lambda:O.source_authority(raw.replace('syntheticusdt','btcusdt'),auth,prior,'fixture'),'SOURCE_DOMAIN')
rejects(lambda:O.source_authority(raw.replace('ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY','wrong'),auth,prior,'fixture'),'SOURCE_DOMAIN')
rejects(lambda:O.source_authority(raw,auth,{**prior,'connected':False},'fixture'),'SOURCE_PRIOR')
src=O.source_module()
ok(src.SERVICE=='df-fr-spot-research.service' and src.LANE==O.SPOT_R2 and src.UNIT==O.SPOT_UNIT)
epoch={'boot':'fixture-new-boot','invocation':'fixture-new-invocation','pid':42,'start_mono_ns':time.monotonic_ns()-10**9,'fragment':'fixture'}
oa={'scope':'ONE_NEW_BASE_SPOT_READ_ONLY_LONG_AUTO_REFERENCE_FRESH_CUT_PILOT','observer_sha256':'fixture','pins':{},'source_epoch':epoch,'source_scope':b['scope'],'source':url,'generation':4,'segment':7}
O.validate_authorization(oa,epoch,b,4,7,'fixture',{});ok(True)
for bad in ({**oa,'scope':'ONE_LANE03_READ_ONLY_LONG_AUTO_REFERENCE_FRESH_CUT_PILOT'},{**oa,'generation':3},{**oa,'segment':6},{**oa,'source':'old'},{**oa,'source_scope':'old'},{**oa,'source_epoch':{**epoch,'boot':'old'}},{**oa,'source_epoch':{**epoch,'invocation':'old'}}):
 rejects(lambda bad=bad:O.validate_authorization(bad,epoch,b,4,7,'fixture',{}),'ACTUAL_AUTH')
rejects(lambda:src.guard(epoch,time.monotonic_ns()+10**9,observe=lambda:{**epoch,'boot':'old'},unheld=lambda:None),'SOURCE_PROCESS_CHANGED')
rejects(lambda:src.guard(epoch,time.monotonic_ns()+10**9,observe=lambda:{**epoch,'invocation':'old'},unheld=lambda:None),'SOURCE_PROCESS_CHANGED')
def fake_db(db,n=50,wrong_scope=False,gap=False,stale=False):
 q=sqlite3.connect(db)
 q.executescript("PRAGMA application_id=1145459274; PRAGMA user_version=1; CREATE TABLE meta(singleton,scope,source); CREATE TABLE sessions(generation,state,connected_mono); CREATE TABLE segments(generation,segment,state,last_index); CREATE TABLE observations(seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono)")
 q.execute('PRAGMA application_id=0x4446524a')
 cn=epoch['start_mono_ns']-100 if stale else epoch['start_mono_ns']+100
 q.execute('insert into meta values(1,?,?)',('wrong' if wrong_scope else b['scope'],url));q.execute("insert into sessions values(4,'ACTIVE',?)",(cn,));q.execute("insert into segments values(4,7,'ACTIVE',?)",(n,))
 rx0=epoch['start_mono_ns']+1000
 for i in range(1,n+1):
  rx=rx0+i*100;op=60000*i+(60000 if gap and i>=30 else 0)
  k={'x':True,'i':'1m','s':'SYNTHETICUSDT','t':op,'T':op+59999,'o':'1','h':'2','l':'1','c':'2','v':'3'}
  wire={'k':k,'E':op+60000};env={'wire_text':json.dumps(wire),'payload':wire,'received_mono_ns':rx}
  receipt={'record_index':i,'real_orders':0,'virtual_fills':False,'decision_eligible':False}
  q.execute('insert into observations values(?,?,?,?,?,?,?,?,?,?,?)',(i,op,op+60000,4,7,i,rx,json.dumps(k),json.dumps(env),json.dumps(receipt),rx+10))
 q.commit();q.close();os.chmod(db,0o600)
with tempfile.TemporaryDirectory() as td:
 def fixture(tag,**kw):
  db=Path(td)/tag;fake_db(db,**kw);return db
 db=fixture('good')
 cut=time.monotonic_ns();snap=src.snapshots(db,b,epoch,cut=cut)
 ok(len(snap['rows'])==50 and snap['next_source_index']==51)
 pre,start=O.prepare_preheat(snap,cut);ok(len(pre)==49 and start['next_source_index']==51)
 rejects(lambda:src.snapshots(fixture('wrong',wrong_scope=True),b,epoch,cut=cut),'SOURCE_DB_ID')
 rejects(lambda:src.snapshots(fixture('gap',gap=True),b,epoch,cut=cut),'SOURCE_GAP_OR_REORDER')
 rejects(lambda:src.snapshots(fixture('stale',stale=True),b,epoch,cut=cut),'SOURCE_SESSION')
 rejects(lambda:src.snapshots(fixture('immature',n=49),b,epoch,cut=cut),'IMMATURE_50')
 # A decision may never bootstrap on a previously exposed last row.
 rejects(lambda:O.fresh_bootstrap(pre,snap['rows'][-1],cut),'FRESH_FIRST_SOURCE_AFTER_PREHEAT')
 # New cut retry guard, as for original R1r2; wrong generation cannot pass.
 wrong={**snap,'generation':3}
 rejects(lambda:src.snapshots(db,b,epoch,wrong,cut=cut,required_after=cut),'SOURCE_SESSION_CHANGED')
 next_db=fixture('next',n=51)
 last=snap['rows'][-1];fresh_cut=last['witness']+1
 pending=src.snapshots(next_db,b,epoch,start,cut=last['witness']+95,required_after=fresh_cut)
 ok('pending_witness' in pending and 'observed_after_cut_witness' in pending)
 res=src.snapshots(next_db,b,epoch,start,cut=last['witness']+101,required_after=fresh_cut)
 ok(O.ticket_for(res)==pending['pending_witness'] and res['rows'][0]['witness']==pending['observed_after_cut_witness'])
 ok(len(O.fresh_bootstrap(pre,res['rows'][0],fresh_cut))==50)
 # First source snapshot cannot accept after-cut witness, even valid.
 cut=snap['rows'][-1]['witness']-1
 rejects(lambda:src.snapshots(db,b,epoch,cut=cut),'ACTIVE_GENERATION_WITNESS_HOLD')
ok(not any((O.R/f).exists() for f in ('authorization.json','native-run-private','manifest.json')))
print(json.dumps({'status':'PASS_BASE_SPOT_RETARGET_DIRECTED_SYNTHETIC','checks':checks,'source_rows_actual':0,'market_requests':0,'actual_authorization_created':False,'actual_run_created':False,'economic_values_output':0},sort_keys=True))
