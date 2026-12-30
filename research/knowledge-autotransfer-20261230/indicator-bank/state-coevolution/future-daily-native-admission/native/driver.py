import json,time,sys,os,copy,subprocess,sqlite3
from pathlib import Path
from df_fr_runtime import task_store,worker,batch_worker
from df_fr_runtime.daily_dynamic_prepare import obj,parse_obj,load_source
from df_fr_runtime.contract import canonical,digest
import bridge,prepare,dual,fixture,checkpoint as cp,source_verifier
R=Path(__file__).resolve().parent;DB=R/'prepare-native.sqlite'
def need(v,e):
 if not v:raise AssertionError(e)
def refuse(f,why):
 try:f()
 except ValueError as e:need(why in str(e),str(e));return
 raise AssertionError(why)
def actual_witness(key):
 # Read a completed native receipt from actual database, then sample actual clocks.
 st=task_store.inspect(DB,key);need(st['state']=='COMPLETED','PREPARE_NOT_DURABLE')
 r=st['receipt'];wall,mono=fixture.clocks()
 return r,{'status':'POST_DURABLE_PREPARE_READ','checkpoint_sha256':cp.dig(r['result']),'task_receipt_sha256':digest(r),'witness_wall_ms':wall,'witness_mono_ns':mono}
if len(sys.argv)>1 and sys.argv[1]=='witness':
 key=sys.argv[2];r,w=actual_witness(key)
 fixture.save(R/'postcommit-witness.json',w);f=prepare.finalize_checkpoint(r['result'],w);fixture.save(R/'finalized-reference-checkpoint.json',f)
 print(json.dumps({'status':'DURABLY_PREPARED_POSTCOMMIT_WITNESSED','key':key,'witness_sha256':digest(w),'final_sha256':digest(f)}));sys.exit(0)
task_store.init(DB);worker.init(DB)
refuse(source_verifier.verify_actual_first,'NATIVE_APPROVAL_PINS_REQUIRED')
receipt,pin,b=load_source();last=receipt['live'][-1]
w,m=fixture.later((last['commit_wall_ms'],last['commit_mono_ns']))
v=obj(w,m);s=parse_obj(v)
refuse(lambda:task_store.submit(DB,canonical(v)),'FIXED_EXPERIMENT_ADMISSION_REQUIRED')
bad=dict(v,source_receipt_sha256='0'*64);refuse(lambda:parse_obj(bad),'DYNAMIC_PREPARE_SPEC')
a=task_store.submit(DB,canonical(v),_captured_experiment=True);key=a['task_key']
need(a['status']=='ADMITTED','ADMIT')
try:actual_witness(key)
except AssertionError as e:assert str(e)=='PREPARE_NOT_DURABLE'
else:raise AssertionError('EARLY_WITNESS')

g=worker.claim(DB,key,'native-prepare')['generation'];result=worker.compute(DB,key,'native-prepare',g)
p=result['result'];draft=p['operation']['decision']['lock'];need(draft['native_persistence']=='PREPARED_NO_COMMIT_CLOCK' and 'commit_wall_ms' not in draft and 'commit_mono_ns' not in draft,'DRAFT_NO_FAKE_CLOCK')
bad=copy.deepcopy(result);bad['result']['first']=0;bad['result_sha256']=digest(bad['result'])
refuse(lambda:worker.commit(DB,key,'native-prepare',g,bad),'RESULT_ORACLE_MISMATCH')
need(worker.commit(DB,key,'native-prepare',g,result)['status']=='COMMITTED','COMMIT')
# Cold independent process reads actual TaskStore and samples witness, writes exclusive journal.
proc=subprocess.run([sys.executable,__file__,'witness',key],capture_output=True,text=True,timeout=30);need(proc.returncode==0,proc.stderr[-1000:]);msg=json.loads(proc.stdout)
wit=json.loads((R/'postcommit-witness.json').read_bytes());f=json.loads((R/'finalized-reference-checkpoint.json').read_bytes())
need(digest(wit)==msg['witness_sha256'] and digest(f)==msg['final_sha256'] and cp.canon(f)==cp.canon(prepare.finalize_checkpoint(p,wit)),'DURABLE_WITNESS_REPLAY')
need(f['rng']==p['rng'] and f['population']==p['population'] and f['generations']==p['generations'] and f['route']['history']==p['route']['history'],'FINALIZE_NO_ECONOMIC_RECOMPUTE')
# Next artificial source arrives AFTER the observed witness; source cadence and history untouched.
_,rows=cp.fixture(cp.bundle());raw=rows[64];nextrow={k:raw[k] for k in ("index","open_ms","end_exclusive_ms","closed","ohlc","base_qty")}
rx=fixture.later((wit['witness_wall_ms'],wit['witness_mono_ns']));fixture.save(R/'next-live-fixture-raw.json',nextrow);co=fixture.later(rx)
nextrow.update({k:b[k] for k in ("source_id","boot_id","source_epoch")});nextrow.update(received_wall_ms=rx[0],received_mono_ns=rx[1],commit_wall_ms=co[0],commit_mono_ns=co[1])
z=copy.deepcopy(receipt);z['live'].append(nextrow)
refuse(lambda:bridge.continuation_preflight(p,z,dual.dig(z),b),'UNFINALIZED_PREDECESSOR')
late=copy.deepcopy(z);late['live'][-1]['received_wall_ms']=wit['witness_wall_ms'];late['live'][-1]['received_mono_ns']=wit['witness_mono_ns']
refuse(lambda:bridge.continuation_preflight(f,late,dual.dig(late),b),'LOCK_COMMIT_BEFORE_NEXT')
o=bridge.continuation_preflight(f,z,dual.dig(z),b);need(o.route.session.n==65 and len(o.route.history)==0,'CONTINUATION_PRECHECK')
badproof=dict(wit,checkpoint_sha256='0'*64);refuse(lambda:prepare.finalize_checkpoint(p,badproof),'PREPARE_BIND')
with sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True) as db:
 counts=[db.execute('SELECT count(*) FROM '+x).fetchone()[0] for x in ('tasks','receipts','fixture_worker_claims')];need(counts==[1,1,1] and db.execute('PRAGMA integrity_check').fetchone()[0]=='ok','DB_INTEGRITY')
need(batch_worker.run(DB,'repeat',1)['attempted']==0,'REPLAY_NO_REPEAT')
out={'status':'PASS_NATIVE_DYNAMIC_FIRST_PREPARE_DURABLE_WITNESS_SYNTHETIC_ONLY','counts':counts,'raw_source_requests':0,'real_orders':0,'prepared_commit_clock_absent':True,'actual_postcommit_witness':True,'cold_native_read':True,'finalize_metadata_only':True,'unfinalized_continuation_refused':True,'next_arrival_equality_refused':True,'valid_next_preflight':True,'rehash_result_refused':True,'actual_source_approval_absent_refused':True,'first_live_only':True,'actual_live_admission':'HOLD','future_source_adapter':'NOT_IMPLEMENTED','no_fake_commit_clock':True}
fixture.save(R/'technical.json',out);print(json.dumps(out,sort_keys=True))
