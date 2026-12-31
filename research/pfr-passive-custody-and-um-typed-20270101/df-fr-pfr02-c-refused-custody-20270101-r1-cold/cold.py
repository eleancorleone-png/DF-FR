"""Independent synthetic-only passive/native custody review."""
import hashlib,json,sys,tempfile,copy,sqlite3,shutil,math,time
from pathlib import Path
H=Path.home();A=H/'df-fr-pfr02-c-refused-custody-20270101-synthetic-r1'
PINS={'custody.py':'bbb187488e68318d7d23049052ea6c92a93f6f22ebfcff591545065d74a21dae','controls.py':'ff718aa789e19b59ea50d8632cc8e1ee212955bcb3074511cc2f33915b30dc15','review.md':'906a6c573e65c3b4355dc5178dd04ffa4e67fccd511577697614e75b5770555c','technical.json':'c50458a1a5b6b04022a49cb6c6927b2cdbeb41381c1c51566688f3acd3870f7a'}
n=0
def ck(x):
 global n
 assert x;n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,TypeError,IndexError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
for k,v in PINS.items():ck((A/k).resolve()==A/k and hashlib.sha256((A/k).read_bytes()).hexdigest()==v)
sys.path.insert(0,str(A));import custody as C
o,p,m=C.build()
ck(C.OPIN=='52bfe9681709c30d62301b892ba9af160fb5cd278ee8f27060fc0b9b774dd128' and C.PPIN=='3b2faae53b9a4e1052a116a2af2d72e23bb03855f6aa4c5f3d47f5184cccb00f')
spec=p.scope(cohort='INDEPENDENT_SYNTHETIC',source='INDEPENDENT_SYNTHETIC',session='SYNTHETIC_COLD_SESSION',boot='SYNTHETIC',first_preheat_open_ms=60000,prior_last_open_ms=0,locks=30,fee=.0025)
def item(i,rx):
 v=100+.03*i+1.7*math.sin(i*.53)+.8*math.cos(i*.11);q=f'{v:.10f}'
 return {'event':{'session_id':spec['session'],'record_index':i,'received_mono_ns':rx,'open_ms':i*60000,'event_ms':i*60000+59999,'open':q,'high':f'{v+.4:.10f}','low':f'{v-.4:.10f}','close':q,'base_qty':str(18+i%11),'source':spec['source'],'prior_witness':None},'source_index':i+300,'seq':i+500,'witness':rx+1}
now=time.monotonic_ns()-10**9;preheat=[item(i,now+i*1000) for i in range(1,50)];cut=preheat[-1]['witness']+1
with tempfile.TemporaryDirectory(dir=C.ROOT,prefix='synthetic-custody-') as name:
 db=Path(name)/'native.sqlite';o.init_db(db);items=[];prev=None;tested_future=False
 for i in range(50,80):
  x=item(i,time.monotonic_ns())
  while time.monotonic_ns()<=x['witness']:pass
  st,rr=C.commit(db,o,p,m,spec,x,preheat=preheat,cut=cut) if i==50 else C.commit(db,o,p,m,spec,x)
  items.append(copy.deepcopy(x));z,s,r=C.rec(db,o,i)
  ck(s==st and r==rr and z[2]<z[3]<z[7]<z[8] and (prev is None or prev[8]<z[2]))
  ck(r['native']['decision']['lock']['id']==r['passive']['plan']['native_lock_id'] and s['passive']['pending'][str(i)]==r['passive']['plan'])
  ck(r['passive']['plan']['history_cut_origin']==i-3 and r['passive']['plan']['mature_feedback_count']==r['native']['decision']['mature_feedback'])
  if i>=52:
   h,old=C.context_from_row(db,o,i-2);ck(old[8]<items[-2]['event']['received_mono_ns'])
   ck(r['passive']['settlement']['native_lock_id']==h['receipt']['decision']['lock']['id'])
   # Alter only AFTER-LOCK just-settled current feedback suffix; the exact
   # passive preparation must not change because ranking uses prior history.
   h0,_=C.context_from_row(db,o,i)
   if len(h0['current']['feedback'])>len(h0['prior']['feedback']):
    fake=copy.deepcopy(h0);fake['current']['feedback'][-1]['movement']+=1
    ck(p.prepare(spec,fake['prior'],fake['current'],fake['receipt'],fake['event'],m)==r['passive']['plan']);tested_future=True
  prev=z
 ck(tested_future)
 oo,pp,nn=C.build();rep=C.cold_replay(db,oo,pp,nn,spec,items,preheat,cut);ck(rep['common_calendar_mature_origins']==28 and rep['pending_unscored']==2)
 # Independent external fixture tamper and omitted suffix are rejected.
 bad=copy.deepcopy(items);bad[2]['event']['close']=bad[2]['event']['open']='99.1';bad[2]['event']['high']='110.0';bad[2]['event']['low']='90.0'
 oo,pp,nn=C.build();reject(lambda:C.cold_replay(db,oo,pp,nn,spec,bad,preheat,cut))
 oo,pp,nn=C.build();reject(lambda:C.cold_replay(db,oo,pp,nn,spec,items[:-1],preheat,cut))
 # Same-row missing witness and independent fixture replay.
 with tempfile.TemporaryDirectory(dir=C.ROOT,prefix='synthetic-custody-') as t:
  clone=Path(t)/'native.sqlite';shutil.copyfile(db,clone);clone.chmod(0o600)
  with sqlite3.connect(clone) as q:q.execute('UPDATE commits SET witness=NULL WHERE i=53')
  reject(lambda:C.rec(clone,o,53));oo,pp,nn=C.build();reject(lambda:C.cold_replay(clone,oo,pp,nn,spec,items,preheat,cut))
 # Structural row reader is not an independent data authority: demonstrate
 # forged predecessor route + rehashed current passive plan may pass rec.
 attacked=False
 for origin in range(51,77):
  z,s,r=C.rec(db,o,origin);h,old=C.context_from_row(db,o,origin)
  if not r['passive']['plan']['eligible_reasons']:continue
  fake=copy.deepcopy(h);fake['prior']['route']['weights']=list(reversed(fake['prior']['route']['weights']))
  try:new=p.prepare(spec,fake['prior'],fake['current'],fake['receipt'],fake['event'],m)
  except (ValueError,KeyError,TypeError):continue
  if new==r['passive']['plan']:continue
  with tempfile.TemporaryDirectory(dir=C.ROOT,prefix='synthetic-custody-') as t:
   clone=Path(t)/'native.sqlite';shutil.copyfile(db,clone);clone.chmod(0o600)
   _,pre,_=C.rec(clone,o,origin-1);pre['native']['route']['weights']=fake['prior']['route']['weights']
   s['passive']['pending'][str(origin)]=new;r['passive']['plan']=new
   with sqlite3.connect(clone) as q:
    q.execute('UPDATE commits SET state=? WHERE i=?',(o.canon(pre),origin-1))
    q.execute('UPDATE commits SET state=?,receipt=? WHERE i=?',(o.canon(s),o.canon(r),origin))
   C.rec(clone,o,origin);ck(True)
   oo,pp,nn=C.build();reject(lambda:C.cold_replay(clone,oo,pp,nn,spec,items,preheat,cut))
  attacked=True;break
 ck(attacked)
 reject(lambda:C.commit(db,o,p,m,spec,items[-1],historical_context={}))
 reject(lambda:C.guarded_db(Path.home()/'not-a-synthetic-source.sqlite'))
print(json.dumps({'status':'GO_SYNTHETIC_SAME_ROW_PASSIVE_CUSTODY_ONLY','independent_checks':n,'locks':30,'mature':28,'pending':2,'actual_reads':0,'actual_requests':0,'actual_authorization':False,'actual_launch':False,'economic_values_output':0,'actual_source_custody':'HOLD','qualification':'NOT_EVALUATED'},sort_keys=True))
