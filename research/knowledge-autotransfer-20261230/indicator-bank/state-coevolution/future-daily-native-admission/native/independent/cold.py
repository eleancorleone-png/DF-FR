import sys,json,os,sqlite3,hashlib,copy,shutil,ast
from pathlib import Path
R=Path(__file__).resolve().parent
A=Path('/home/northstarlab/df-fr-daily-native-admission-20261230-private')
D=Path('/home/northstarlab/df-fr-dual-phase-daily-intake-r1-20261230-private')
O=Path('/home/northstarlab/df-fr-online-durable-20261230-private')
sys.path.insert(0,str(A));sys.path.insert(0,str(A/'candidate/src'));sys.path.insert(0,str(O))
import source_verifier_r4r1 as v,bridge_r4r1 as bridge,prepare,dual
from df_fr_runtime import task_store
import checkpoint as cp
checks=[]
def ck(x,n):assert x,n;checks.append(n)
def bad(f,n):
 try:f()
 except (ValueError,KeyError,OSError):checks.append(n);return
 raise AssertionError(n)
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for f,p in {'source_verifier_r4r1.py':'c2d73b6e12c9cc974be3890c1b861ff4399b9ec9c57498b889e9d175419989f8','source-controls-r4r1.py':'6e6207025358b30fe2c4fd09185be50c4b767c5ac8efe3340990e1c9e539fdb8','source-technical-r4r1.json':'437ef302c806e7a9f10847443ade2418543dd52f8e27ee40144394ff50e63983','bridge_r4r1.py':'bad09e0447fa28c391c39f4f3ef68678f0a461063a17cc600e4cab87d5e138cf','wrapper-template-r4r1.py':'96a24c8697ca58a3bc55405c5766b54be7656d7abafb1867c4e1ae4d60d3770b','actual-first-entry-r4r1.py':'5a9fc9feb560ead97fe1b52fc2114b61b7adbf4489de24329b74d7d57c2132e7','prepare.py':'0fee2ab517e6a3e291b48e6366dff11d09ef6d4382d87d890b8b64e66212b819','technical.json':'c44c129ec348fec477a168f5482a8e8d9b4ad858ed6214dca2593814704ee9b7'}.items():ck(h(A/f)==p,'pin:'+f)
ck(h(D/'dual.py')==h(A/'dual.py')=='40d0a55d2622bd14a9b95e7ef754240bf9b2da679180fcf497f592d1a9397218','dual_r1_exact')
ck(h(D/'delta.py')=='6ead6233fe4d606ccb6d5c80cb32eb014e5690da567186bad18b15083eba56ad','delta_pin')
ck(h(D/'technical.json')=='696696de2acdc93629c98e6ef90e5e5e759a6f48395f0abb8f259071b2650e5e','dual_technical_pin')
ck(v.APPROVED_SOURCE_LOCK is None and v.APPROVED_CLOSURE_AUTHORITY is None,'actual_default_disabled')
bad(v.verify_actual_first,'actual_default_refused_no_real_source_read')
# Independently verify retained physical synthetic disk DB and cold postcommit witness.
dbp=A/'prepare-native.sqlite';before=h(dbp)
with sqlite3.connect(dbp.as_uri()+'?mode=ro',uri=True) as db:
 db.execute('PRAGMA query_only=ON')
 ck(db.execute('PRAGMA integrity_check').fetchone()==('ok',),'db_integrity')
 ck(db.execute('PRAGMA foreign_key_check').fetchall()==[],'db_fk')
 for t in ('tasks','receipts','fixture_worker_claims'):ck(db.execute('SELECT count(*) FROM '+t).fetchone()==(1,),t)
 key,psh,praw,state,rraw,rsha,g,cs=db.execute('SELECT task_key,spec_sha,payload,state,result,result_sha,generation,claim_state FROM tasks JOIN receipts USING(task_key) JOIN fixture_worker_claims USING(task_key)').fetchone()
 p=json.loads(praw);r=json.loads(rraw);z=r['result'];ck(state=='COMPLETED' and cs=='COMMITTED' and g==1,'native_commit_claim')
 ck(cp.dig(p)==psh and cp.dig(r)==rsha and cp.dig(z)==r['result_sha256'],'db_receipt_digest')
 ck(cp.canon(p)==praw and cp.canon(r)==rraw,'db_canonical')
 ck(z['scope']['clock_state']=='ARTIFICIAL_ARRIVAL_ONLY' and len(z['receipt']['live'])==1,'synthetic_source_only')
 ck(task_store.inspect(dbp,key)['receipt']==r,'production_read_entry')
 lock=z['operation']['decision']['lock'];ck(lock['native_persistence']=='PREPARED_NO_COMMIT_CLOCK' and 'commit_wall_ms' not in lock and 'commit_mono_ns' not in lock,'no_guess_commit')
 ck(not z['route']['history'] and list(dict(z['records']))==[len(z['receipt']['history']['rows'])],'history_not_decision')
 w=json.loads((A/'postcommit-witness.json').read_bytes());final=json.loads((A/'finalized-reference-checkpoint.json').read_bytes())
 ck(w['checkpoint_sha256']==cp.dig(z) and w['task_receipt_sha256']==cp.dig(r),'postcommit_receipt_pin')
 ck(prepare.finalize_checkpoint(z,w)==final,'metadata_final_exact')
 ck(all(final[k]==z[k] for k in ('population','rng','generations','receipt','suitability','lifecycle')) and final['route']['history']==z['route']['history'],'no_economic_recompute')
 bad(lambda:prepare.finalize_checkpoint(z,dict(w,witness_mono_ns=lock['decision_mono_ns'])),'equal_decision_witness_refused')
 # Test actual guard seam on fixture-only receipt; no market source.
 rr=copy.deepcopy(z['receipt']);old=rr['live'][0];nextrow=copy.deepcopy(old);nextrow.update(index=old['index']+1,open_ms=old['open_ms']+dual.DAY,end_exclusive_ms=old['end_exclusive_ms']+dual.DAY,received_wall_ms=w['witness_wall_ms']+10,commit_wall_ms=w['witness_wall_ms']+11,received_mono_ns=w['witness_mono_ns']+100,commit_mono_ns=w['witness_mono_ns']+200);rr['live'].append(nextrow)
 bad(lambda:bridge.continuation_preflight(z,rr,dual.dig(rr),rr['binding']),'unfinalized_predecessor')
 ck(bridge.continuation_preflight(final,rr,dual.dig(rr),rr['binding']).route.session.n==len(rr['history']['rows'])+2,'strict_next_prefix')
 late=copy.deepcopy(rr);late['live'][-1]['received_wall_ms']=w['witness_wall_ms'];bad(lambda:bridge.continuation_preflight(final,late,dual.dig(late),late['binding']),'next_local_wall_equality_refused')
 # Author's previous gap: exact current R1 snapshot rejects local wall after next receipt even if mono before next.
 b=bridge.bundle();sess=b[2].build_from_receipt(b[11],b[12],b[8],b[9],rr,dual.dig(rr),rr['binding'])
 bad(lambda:sess.snapshot(old['index'],nextrow['received_wall_ms']+1,old['commit_mono_ns']+1),'dual_r1_non_tail_wall_guard')
 zsess=b[2].build_from_receipt(b[11],b[12],b[8],b[9],z['receipt'],dual.dig(z['receipt']),z['receipt']['binding'])
 zsess.snapshot(old['index'],nextrow['received_wall_ms']+1,old['commit_mono_ns']+1)
 bad(lambda:b[2].extend_verified_receipt(zsess,b[11],b[12],b[8],b[9],rr,dual.dig(rr),rr['binding']),'dual_r1_extension_wall_guard')
ck(h(dbp)==before,'retained_db_unchanged')
# Copy synthetic author fixture only; local fake authority pins never touch actual future prelock.
fixture=A/'source-verifier-artificial-r4r1';F=R/'verifier-copy'
shutil.copytree(fixture,F,ignore=shutil.ignore_patterns('terminal-hold.json','__pycache__'))
f=F/'cohort-private'
v.SOURCE_DIR=F;v.APPROVED_SOURCE_LOCK=h(f/'cohort-lock.private.json');v.APPROVED_CLOSURE_AUTHORITY=h(f/'history-closure-authority.private.json')
rec,pin,binding=v.verify_actual_first()
ck(rec['binding']==binding and pin==h(f/'receipt.private.json'),'synthetic_layout_reparse')
# Change x flag in synthetic raw and rebind all affected hash sidecars; pinned source closure still must refuse.
orig_wire=json.loads((f/'live-first-source.private.bin').read_bytes());orig_wire['k']['x']=False
def write(name,obj): (f/name).write_bytes(v.canon(obj))
write('live-first-source.private.bin',orig_wire)
auth=json.loads((f/'live-first-authority.private.json').read_bytes());auth['source_event_private_sha256']=h(f/'live-first-source.private.bin');write('live-first-authority.private.json',auth)
write('live-first-final-witness.private.json',{'status':'FINAL_LIVE_SOURCE_COMMIT','receipt_sha256':h(f/'receipt.private.json'),'authority_sha256':h(f/'live-first-authority.private.json')})
bad(v.verify_actual_first,'self_rehashed_unclosed_live_refused')
out={'status':'GO_SCOPED_SYNTHETIC_DUAL_R1_AND_NATIVE_PREPARE_ONLY','checks':checks,'count':len(checks),'actual_approval_pins':'NONE','actual_live_admission':'HOLD','requires_external_normal_stage_exit_before_sealing':True,'network_requests':0,'real_orders':0}
with (R/'cold-receipt.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(out,sort_keys=True))
