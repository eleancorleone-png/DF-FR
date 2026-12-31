"""Synthetic same-row write/readback and independent cold custody attacks."""
import tempfile,copy,json,math,time,sqlite3,shutil
from pathlib import Path
import custody as C
n=0
def ck(x):
 global n
 if not x:raise AssertionError('CHECK')
 n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,TypeError,IndexError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
def item(i,rx):
 closing=100+.07*i+2*math.sin(i*.4)+1.3*math.cos(i*.13);v=f'{closing:.10f}';open_ms=60000*i
 e={'session_id':'CUSTODY-SYNTHETIC','record_index':i,'received_mono_ns':rx,'open_ms':open_ms,'event_ms':open_ms+59999,'open':v,'high':f'{closing+.5:.10f}','low':f'{closing-.5:.10f}','close':v,'base_qty':str(30+i%17),'source':'CUSTODY-SYNTHETIC','prior_witness':None}
 return {'event':e,'source_index':i+100,'seq':i+200,'witness':rx+1}
o,p,native=C.build();spec=p.scope(cohort='SYNTHETIC-CUSTODY',source='CUSTODY-SYNTHETIC',session='CUSTODY-SYNTHETIC',boot='SYNTHETIC',first_preheat_open_ms=60000,prior_last_open_ms=0,locks=30,fee=.0025)
now=time.monotonic_ns()-10**9;preheat=[item(i,now+i*1000) for i in range(1,50)];cut=preheat[-1]['witness']+1
with tempfile.TemporaryDirectory(dir=C.ROOT,prefix='synthetic-custody-') as name:
 db=Path(name)/'native.sqlite';o.init_db(db);items=[]
 for i in range(50,80):
  it=item(i,time.monotonic_ns())
  while time.monotonic_ns()<=it['witness']:pass
  if i==50:
   st,r=C.commit(db,o,p,native,spec,it,preheat=preheat,cut=cut)
  else:
   # Caller cannot supply a historical context; source item only.
   reject(lambda:C.commit(db,o,p,native,spec,it,historical_context={}))
   st,r=C.commit(db,o,p,native,spec,it)
  items.append(copy.deepcopy(it));z,ss,rr=C.rec(db,o,i)
  ck(z[2]<z[3]<z[7]<z[8] and ss==st and rr==r)
  ck(rr['native']['decision']['lock']['id']==rr['passive']['plan']['native_lock_id'])
  if i>=52:
   h,old=C.context_from_row(db,o,i-2);ck(old[8]<items[-2]['event']['received_mono_ns'] and r['passive']['settlement']['native_lock_id']==h['receipt']['decision']['lock']['id'])
 o2,p2,m2=C.build();rep=C.cold_replay(db,o2,p2,m2,spec,items,preheat,cut)
 ck(rep['common_calendar_mature_origins']==28 and rep['pending_unscored']==2)
 # A late/fake source index cannot become an additional persisted decision.
 bad=copy.deepcopy(items[-1]);bad['event']['record_index']+=1
 reject(lambda:C.commit(db,o,p,native,spec,bad))
 # Adversary rewrites BOTH original predecessor state and rehashed passive
 # current plan in a copied synthetic DB, mimicking R2 naked-context gap.
 # Independent replay of exact external fixture rejects modification.
 attacked=False
 for origin in range(51,77):
  row,s,r=C.rec(db,o,origin);h,z=C.context_from_row(db,o,origin)
  old=r['passive']['plan']
  if not old['eligible_reasons']:continue
  fake=copy.deepcopy(h);fake['prior']['route']['weights']=list(reversed(fake['prior']['route']['weights']))
  try:altered=p.prepare(spec,fake['prior'],fake['current'],fake['receipt'],fake['event'],native)
  except (ValueError,KeyError,TypeError):continue
  if altered==old:continue
  with tempfile.TemporaryDirectory(dir=C.ROOT,prefix='synthetic-custody-') as t:
   clone=Path(t)/'native.sqlite';shutil.copyfile(db,clone);clone.chmod(0o600)
   q,pre,pr=C.rec(clone,o,origin-1);pre['native']['route']['weights']=fake['prior']['route']['weights']
   s['passive']['pending'][str(origin)]=altered;r['passive']['plan']=altered
   with sqlite3.connect(clone) as c:
    c.execute('UPDATE commits SET state=? WHERE i=?',(o.canon(pre),origin-1));c.execute('UPDATE commits SET state=?,receipt=? WHERE i=?',(o.canon(s),o.canon(r),origin))
   # Structural row read alone does not authenticate a corrupted DB.
   C.rec(clone,o,origin);ck(True)
   oo,pp,nn=C.build();reject(lambda:C.cold_replay(clone,oo,pp,nn,spec,items,preheat,cut))
  attacked=True;break
 ck(attacked)
 # Independent same-row witness failure, even with unchanged original plan.
 with tempfile.TemporaryDirectory(dir=C.ROOT,prefix='synthetic-custody-') as t:
  clone=Path(t)/'native.sqlite';shutil.copyfile(db,clone);clone.chmod(0o600)
  with sqlite3.connect(clone) as c:c.execute('UPDATE commits SET witness_done=NULL WHERE i=55')
  reject(lambda:C.rec(clone,o,55))
  oo,pp,nn=C.build();reject(lambda:C.cold_replay(clone,oo,pp,nn,spec,items,preheat,cut))
 # Exact actual fixture source identity not consulted; only synthetic row.
 reject(lambda:C.guarded_db(Path.home()/'not-a-synthetic-source.sqlite'))
print(json.dumps({'status':'PASS_SYNTHETIC_NATIVE_SAME_ROW_CUSTODY_ONLY','checks':n,'locks':30,'mature':28,'pending':2,'actual_reads':0,'actual_requests':0,'actual_launch':False,'economic_values_output':0,'actual_custody':'PENDING_INDEPENDENT_ACTUAL_SOURCE_PROOF'}))
