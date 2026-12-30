import sys,os,fcntl,json,hashlib,contextlib,io,copy
from pathlib import Path
A=Path('/home/northstarlab/df-fr-lane03-daily-source-candidate-20261230-private')
R=Path(__file__).resolve().parent
sys.path.insert(0,str(A))
import source_adapter_r4 as s,clock_authority_r2 as c
pins={'source_adapter_r4.py':'1e3c05ac5286c5b3f2bdc287203f407087f8758dd527999b80208a7fd80cea08','controls_r4.py':'79bd5ffde78af89faf2e0e4d1a4acd0cdb1c92aee107b1f16b21abaf4421ec2f','clock_authority_r2.py':'f4f5ebe8c26f2102b19102a05d3bb2dfceb29c12113b5b70be0ec6a8d72b32c0'}
checks=[]
def ck(x,n):assert x,n;checks.append(n)
def reject(fn,n):
 try:fn()
 except (ValueError,KeyError):checks.append(n);return
 raise AssertionError(n)
for fn,h in pins.items():ck(hashlib.sha256((A/fn).read_bytes()).hexdigest()==h,'pin:'+fn)
q={'identity':{'source_id':'SYNTHETIC','venue':'SYNTHETIC','symbol':'SYNTHETICUSDT'},'source_epoch':'synthetic-epoch','boot_id':'synthetic-boot','source_code_sha256':pins['source_adapter_r4.py'],'clock_code_sha256':pins['clock_authority_r2.py']}
s.boot=lambda:q['boot_id'];s.wall=lambda:s.LIVE_CLOSE-60000
def buildcase(name,flaw=None):
 root=R/name;root.mkdir(mode=0o700)
 s.save(root/'cohort-lock.private.json',q);lock=s.digest((root/'cohort-lock.private.json').read_bytes())
 for stage in ('clock','history'):
  s.save(root/(stage+'-authorization.json'),{'scope':'ONE_NEW_DAILY_SOURCE_STAGE_ONLY','stage':stage,'cohort_lock_sha256':lock,'source_code_sha256':q['source_code_sha256']})
  s.save(root/(stage+'-reservation.json'),{'scope':stage,'max_requests':1})
 f=s.FIRST;raw=json.dumps({'serverTime':f+1}).encode()
 sent=(f+120000,1000);rx=(f+120001,2000);co=(f+120002,3000)
 headers={} if flaw!='cache' else {'Age':'1'}
 a=c.authority(q,raw,{},sent,rx,co,f)
 r={'schema':'ONE_VENUE_TIME_HISTORY_BOUND_ONLY','cohort_lock_sha256':lock,'source_epoch':q['source_epoch'],'boot_id':q['boot_id'],'request_url':c.BASE,'request_cache_control':'no-cache, no-store','http_status':200,'headers':headers,'send':sent,'receive':rx,'commit':co,'raw_sha256':s.digest(raw)}
 s.write(root/'clock-source.private.bin',raw);s.save(root/'clock-receipt.private.json',r);s.save(root/'history-closure-authority.private.json',a)
 def dig(name):return s.digest((root/name).read_bytes())
 s.save(root/'clock-final-witness.private.json',{'status':'FINAL_CLOCK_COMMIT','receipt_sha256':dig('clock-receipt.private.json'),'authority_sha256':dig('history-closure-authority.private.json')})
 req={'schema':'ONE_HISTORY_REQUEST_PROOF','source_epoch':q['source_epoch'],'boot_id':q['boot_id'],'clock_authority_sha256':dig('history-closure-authority.private.json'),'send_wall_ms':f+120003,'send_mono_ns':4000,'received_wall_ms':f+120004,'received_mono_ns':5000,'commit_wall_ms':f+120005,'commit_mono_ns':6000}
 if flaw=='early':req['send_mono_ns']=2999
 if flaw=='expired':
  req['send_mono_ns']=a['valid_until_mono_ns'];req['received_mono_ns']=req['send_mono_ns']+1000;req['commit_mono_ns']=req['send_mono_ns']+2000
 if flaw=='wrongpin':req['clock_authority_sha256']='1'*64
 s.save(root/'history-request.private.json',req)
 rows=[]
 for i in range(60):
  t=s.START+i*s.DAY;rows.append([t,'1','3','1','2','4',t+s.DAY-1,'8',1,'2','4','0'])
 hraw=json.dumps(rows).encode();s.write(root/'history-source.private.bin',hraw)
 sc=s.scope(q['identity'],q['boot_id'],q['source_epoch'])
 hist=s.make_history(sc,hraw,s.parse_history(rows),(req['received_wall_ms'],req['received_mono_ns']),(req['commit_wall_ms'],req['commit_mono_ns']))
 if flaw=='rehashed_history':hist['rows'][0]['base_qty']='9'
 b=dict(**sc,clock_state=s.CLOCK,source_lock_sha256=lock,history_batch_sha256=s.digest(s.canon(hist)))
 s.save(root/'history.private.json',hist);s.save(root/'binding.private.json',b)
 s.save(root/'history-final-witness.private.json',{'status':'FINAL_HISTORY_COMMIT','history_sha256':dig('history.private.json'),'binding_sha256':dig('binding.private.json'),'request_sha256':dig('history-request.private.json')})
 return root,hist,b
root,h,b=buildcase('past-valid')
ck(s.verify_history(root,q,h,b)==s.scope(q['identity'],q['boot_id'],q['source_epoch']),'past_window_verified_not_current_time')
for flaw in ('early','expired','wrongpin','cache','rehashed_history'):
 root,h,b=buildcase('case-'+flaw,flaw)
 reject(lambda:s.verify_history(root,q,h,b),'reject_'+flaw)
# Failure of non-owner flock held by other FD must NOT create terminal.
f=R/'r4-fake-lock';f.mkdir(mode=0o700);cohort=f/'cohort-private';cohort.mkdir(mode=0o700)
s.save(cohort/'history-reservation.json',{'scope':'history','max_requests':1})
fd=os.open(f/'daily-cohort-process.lock',os.O_CREAT|os.O_RDWR,0o600);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
s.R=f
sys.argv=['synthetic','history']
def runbad():
 with contextlib.redirect_stdout(io.StringIO()):
  try:s.main()
  except SystemExit as e:assert e.code==1
  else:raise AssertionError('failure not refused')
runbad();ck(not (cohort/'terminal-hold.json').exists(),'competing_flock_no_mutation');os.close(fd)
# Duplicate reservation in owned process must also not pollute previous receipt.
s.history=lambda root:s.save(root/'history-reservation.json',{},lambda:s.own('history'))
runbad();ck(not (cohort/'terminal-hold.json').exists(),'duplicate_reservation_no_mutation')
# Own reservation then failure must terminate isolated stage.
f2=R/'r4-own';f2.mkdir(mode=0o700);co2=f2/'cohort-private';co2.mkdir(mode=0o700);s.R=f2
def owned_bad(root):
 s.save(root/'history-reservation.json',{},lambda:s.own('history'))
 raise ValueError('FIXTURE_LATE_FINAL_GUARD')
s.history=owned_bad
runbad();ck((co2/'terminal-hold.json').exists(),'owned_failure_writes_terminal')
# Window recheck helper does reject post-witness late/changed boot, strict both time domains.
s.wall=lambda:s.FIRST+300000
reject(lambda:s.window(q,s.FIRST+120000,s.FIRST+300000,10**30),'deadline_wall')
s.wall=lambda:s.FIRST+120000
reject(lambda:s.window(q,s.FIRST+120000,s.FIRST+300000,0),'deadline_mono')
s.boot=lambda:'different'
reject(lambda:s.window(q,s.FIRST+120000,s.FIRST+300000,10**30),'boot_guard')
out={'status':'GO_SCOPED_R4_SOURCE_STAGE_CANDIDATE_ONLY','checks':checks,'count':len(checks),'network_requests':0,'real_orders':0,'absolute_clock':'HOLD','venue_clock_regression_or_unreported_cache':'NOT_PROVEN','actual_prepare_or_authorization':0}
with (R/'r4-cold-receipt.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(out,sort_keys=True))
