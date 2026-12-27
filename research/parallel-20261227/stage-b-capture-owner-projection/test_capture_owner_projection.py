"""Actual installed Owner row projection over completed, pre-freeze metadata checkpoint."""
import hashlib,json,pathlib,subprocess,sys,shutil
R=pathlib.Path(__file__).resolve().parent
TASK,INDEX,CP,OLD=map(pathlib.Path,sys.argv[1:5])
NEW=R/'venv/bin/df-fr'
PIN='e1b1fc3da3e4cb5a05c302a25dc2f582784483eaa58b6fb9a04ad8e494e44f99'
TASK_PIN='89c3c404c6396cc1cc6b3fe7c88342735664130b143a229218c79dce3d0d05e8'
SID='capture-archive-progress'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=lambda p:{x.name:sha(x) for x in p.iterdir()}
assert sha(TASK)==TASK_PIN and sha(INDEX)==PIN
cp_before=files(CP);assert len(cp_before)==6
tail=sorted(CP.iterdir())[-1];tail_data=json.loads(tail.read_text())
calls=0;checks=0
def check(ok):
 global checks
 assert ok
 checks+=1
def run(cli,*args,refuse=None):
 global calls
 p=subprocess.run([str(cli),'runtime-status',str(TASK),*map(str,args)],capture_output=True,text=True,check=False);calls+=1
 if refuse:
  assert p.returncode==2 and not p.stdout.strip() and json.loads(p.stderr)['reason']==refuse
  return None
 assert p.returncode==0,p.stderr
 return json.loads(p.stdout)
def args(directory=CP,pin=PIN):
 return ('--capture-progress-index',INDEX,'--capture-progress-directory',directory,'--capture-progress-index-sha256',pin)
def norm(x):
 if isinstance(x,dict):return {k:norm(v) for k,v in x.items() if k not in ('read_at','runtime_version')}
 if isinstance(x,list):return [norm(v) for v in x]
 return x
old=run(OLD);base=run(NEW)
check(old['runtime_version']=='0.5.9' and base['runtime_version']=='0.5.11')
check(norm(old)==norm(base))
v=run(NEW,*args());s=v['sources'][SID]
check(v['runtime_version']=='0.5.11' and v['scope']==base['scope']+'_PLUS_SEPARATE_CAPTURE_ARCHIVE_PROGRESS_STATUS')
check(s['source_type']=='PRIVATE_PRE_FREEZE_CAPTURE_METADATA_CHECKPOINT' and s['index_sha256']==PIN and s['checkpoint_sha256']==sha(tail))
check(s['recorded_receive_ns']==str(tail_data['last_receive_ns']) and s['recorded_cutoff_ns']==str(tail_data['cutoff_ns']))
check(s['book_records_by_asset']==tail_data['book_records_by_asset'] and s['coverage']=='AFTER_CAPTURE')
check(s['freshness']=='NOT_CURRENT_ARCHIVE_ONLY' and not s['decision_eligible'] and not s['execution_eligible'] and s['real_orders']==0)
newrows=[a for d in v['domains'].values() for a in d if a['source']==SID]
check(len(newrows)==9 and all(set(x)=={'key','label','value','unit','status','source'} for x in newrows))
rows={a['key']:a for a in newrows}
check(rows['capture-progress-checkpoints']['value']==6 and rows['capture-progress-messages']['value']==25000 and rows['capture-progress-book-records']['value']==24963)
check(rows['capture-progress-ordinal']['value']==24999 and rows['capture-progress-remaining']['value']==0)
check(rows['capture-progress-completeness']['status']=='UNKNOWN' and rows['capture-progress-decision']['status']=='HOLD')
check(v['domains']['market']==base['domains']['market'] and v['task_history']==base['task_history'] and v['research_task_details']==base['research_task_details'])
back=json.loads(json.dumps(v));del back['sources'][SID];back['scope']=base['scope'];back['domains']={k:[a for a in rows if a['source']!=SID] for k,rows in back['domains'].items()}
check(norm(back)==norm(base))
# A distinct installed process reads the same source state, no advancement or new files.
again=run(NEW,*args())
check(norm(again)==norm(v) and files(CP)==cp_before)
# Empty checkpoint directory is explicitly not recorded, not a zero/current observation.
empty=R/'empty-checkpoints';empty.mkdir()
e=run(NEW,*args(empty));es=e['sources'][SID]
er={a['key']:a for d in e['domains'].values() for a in d if a['source']==SID}
check(es['state']=='NOT_RECORDED' and es['checkpoint_sha256'] is None and es['recorded_receive_ns'] is None)
check(all(er[k]['value'] is None for k in ('capture-progress-checkpoints','capture-progress-messages','capture-progress-book-records','capture-progress-ordinal','capture-progress-remaining')) and not list(empty.iterdir()))
run(NEW,'--capture-progress-index',INDEX,refuse='CAPTURE_PROGRESS_ALL_ARGUMENTS_REQUIRED');check(True)
run(NEW,*args(CP,'0'*64),refuse='CAPTURE_PROGRESS_METADATA_REJECTED');check(True)
missing=R/'missing-checkpoint-dir';run(NEW,*args(missing),refuse='CAPTURE_PROGRESS_METADATA_REJECTED');check(not missing.exists())
bad=R/'bad-checkpoints';shutil.copytree(CP,bad)
p=sorted(bad.iterdir())[-1];obj=json.loads(p.read_text());obj['page']['message_identity_sha256']='0'*64;p.write_text(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True)+'\n')
bad_before=files(bad);run(NEW,*args(bad),refuse='CAPTURE_PROGRESS_METADATA_REJECTED');check(files(bad)==bad_before)
check(sha(TASK)==TASK_PIN and sha(INDEX)==PIN and files(CP)==cp_before)
print(json.dumps({'status':'PASS_SCOPED_EXISTING_OWNER_SEVEN_DOMAIN_CAPTURE_PROGRESS_OVERLAY','checks':checks,'actual_installed_processes':calls,'base_runtime':'0.5.9','candidate_runtime':'0.5.11','old_no_option_equal_except_runtime_read_at':True,'optional_source_rows':9,'checkpoint_count':6,'messages':25000,'book_records':24963,'remaining_at_recorded_cutoff':0,'last_ordinal':24999,'recorded_receive_ns_decimal_string':s['recorded_receive_ns'],'recorded_cutoff_ns_decimal_string':s['recorded_cutoff_ns'],'checkpoint_sha256':s['checkpoint_sha256'],'source_index_sha256':PIN,'task_db_sha256':TASK_PIN,'source_and_tasks_and_checkpoints_unchanged':True,'empty_not_recorded_not_zero':True,'missing_not_created':True,'wrong_pin_and_tail_digest_refused':True,'market_task_control_qualification_unchanged':True,'actual_owner_production_binding':'HOLD','v7_archive_changed':False,'site_deployed':False,'real_market_requests':0,'real_orders':0,'worker_or_consume_rerun':False},indent=2,sort_keys=True))
