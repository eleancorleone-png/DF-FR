'''Synthetic source snapshot/wait controls; no market source is opened.
Actual pinned verifier transaction, only payload conversion replaced for fixture.
'''
import copy,json,os,sqlite3,tempfile,types
from pathlib import Path
import observer as O
os.umask(0o077)
root=Path(__file__).resolve().parent
clock=types.SimpleNamespace(monotonic_ns=lambda:2000,sleep=lambda _:None)
O.time=clock
src=O.source_module()
g=src.snapshots.__globals__
g['time']=clock
g['check_row']=lambda r,b,gen,seg,i:{'source_index':r[5],'seq':r[0],'witness':r[-1],'event':{'received_mono_ns':r[6],'open_ms':r[1],'event_ms':r[2],'record_index':i}}
prior={'generation':1,'segment':1,'next_source_index':2,'offset':0,'rows':[{'source_index':1,'seq':1,'witness':900,'event':{'open_ms':60000,'event_ms':120000}}]}
row=(2,120000,180000,1,1,2,1100,1300)
b={'scope':'syn','source':'syn'};epoch={'start_mono_ns':1}
checks=[]
def ck(name,cond):
 assert cond,name
 checks.append(name)
def fail(name,call,category):
 try:call()
 except ValueError as e:ck(name,str(e)==category)
 else:raise AssertionError(name)
def setclock(vals):
 q=iter(vals);clock.monotonic_ns=lambda:next(q)
def ticket(r=row,after=1000,cut=1200,now=1400):
 clock.monotonic_ns=lambda:now
 return O.pending_ticket([r],1,1,2,2,prior,after,cut)
def change(r,i,v):
 l=list(r);l[i]=v;return tuple(l)
t=ticket();ck('after_cut_returns_ticket_only',t['observed_after_cut_witness']==1300 and 'rows' not in t)
ck('null_path_unchanged','observed_after_cut_witness' not in ticket(change(row,7,None)))
fail('future_witness',lambda:ticket(change(row,7,1500)),'SOURCE_WITNESS_AFTER_CUT_HOLD')
fail('invalid_witness_order',lambda:ticket(change(row,7,1099)),'SOURCE_WITNESS_ORDER_HOLD')
fail('cut_not_after',lambda:ticket(cut=1300),'SOURCE_WITNESS_AFTER_CUT_HOLD')
fail('old_tail',lambda:ticket(change(row,5,1)),'PENDING_NOT_EXACT_NEXT_TAIL')
fail('gap',lambda:ticket(change(row,1,180000)),'PENDING_SOURCE_GAP_OR_ORDER')
fail('prior_durable_late',lambda:ticket(after=1100),'PENDING_LATE_DECISION')
fail('wrong_scope',lambda:ticket(change(row,3,2)),'PENDING_NOT_EXACT_NEXT_TAIL')
fail('wait_bound',lambda:ticket(now=1100+O.MAX_PENDING_WITNESS_NS+1),'SOURCE_WITNESS_PENDING_TIMEOUT_HOLD')
def met():return {'pending_witness_rows_seen':0,'pending_witness_rows_resolved':0,'pending_witness_polls':0}
nxt={'generation':1,'segment':1,'offset':0,'rows':[{'source_index':2,'seq':2,'witness':1300,'event':{'received_mono_ns':1100,'open_ms':120000,'event_ms':180000}}],'next_source_index':3}
def mocked(items):
 it=iter(items);setclock([1200,1400,1500,1501,1600,1601])
 return O.wait_next(types.SimpleNamespace(LANE=root,snapshots=lambda *_,**__:next(it)),b,epoch,prior,1000,lambda:None,met())
bad=copy.deepcopy(nxt);bad['rows'][0]['witness']=1301
fail('resolved_witness_mutation',lambda:mocked([t,bad]),'PENDING_WITNESS_CHANGED')
bad=copy.deepcopy(nxt);bad['rows'][0]['event']['event_ms']+=1
fail('resolved_identity_mutation',lambda:mocked([t,bad]),'PENDING_RESOLUTION_ID_CHANGED')
bad=copy.deepcopy(t);bad.pop('observed_after_cut_witness')
fail('nonnull_reverted_to_null',lambda:mocked([t,bad]),'PENDING_WITNESS_CHANGED')
with tempfile.TemporaryDirectory(dir=root) as td:
 p=Path(td)/'live.sqlite'
 with sqlite3.connect(p) as db:
  db.executescript('''PRAGMA application_id=1145459274; PRAGMA user_version=1;
  CREATE TABLE meta(singleton,scope,source);
  INSERT INTO meta VALUES(1,'syn','syn');
  CREATE TABLE sessions(generation,state,connected_mono);
  INSERT INTO sessions VALUES(1,'ACTIVE',10);
  CREATE TABLE segments(generation,segment,state,last_index);
  INSERT INTO segments VALUES(1,1,'ACTIVE',2);
  CREATE TABLE observations(seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono);
  INSERT INTO observations VALUES(1,60000,120000,1,1,1,800,'fixture','fixture','fixture',900);
  INSERT INTO observations VALUES(2,120000,180000,1,1,2,1100,'fixture','fixture','fixture',1300);''')
  db.execute('PRAGMA application_id=0x4446524a')
 os.chmod(p,0o600)
 # 1st clock = cut, 2nd = pending_ticket actual time, 3rd = wait bound,
 # 4th = fresh-cut, 5th = final wait bound. Actual full transactions both times.
 setclock([1200,1400,1450,1500,1550])
 M=met();ad=types.SimpleNamespace(LANE=p.parent,snapshots=src.snapshots)
 out=O.wait_next(ad,b,epoch,prior,1000,lambda:None,M)
 ck('actual_tx_resolved_after_fresh_cut',out['rows'][0]['witness']==1300 and M['after_cut_rows_seen']==M['after_cut_rows_resolved']==1 and M['pending_witness_polls']==1)
 with sqlite3.connect(p) as db:
  db.execute('UPDATE observations SET witness_mono=1600 WHERE record_index=1')
 clock.monotonic_ns=lambda:1700
 fail('prior_row_bad_in_tx',lambda:src.snapshots(p,b,epoch,prior,cut=1500,required_after=1000),'PENDING_NOT_EXACT_NEXT_TAIL')
 with sqlite3.connect(p) as db:
  db.execute('UPDATE observations SET witness_mono=900 WHERE record_index=1')
  db.execute('UPDATE segments SET last_index=3')
  db.execute("INSERT INTO observations VALUES(3,180000,240000,1,1,3,1700,'fixture','fixture','fixture',1800)")
 fail('no_catchup_in_tx',lambda:src.snapshots(p,b,epoch,prior,cut=2000,required_after=1000),'SOURCE_ADVANCED_BEYOND_NEXT')
 with sqlite3.connect(p) as db:
  db.execute('UPDATE segments SET segment=2')
  db.execute('UPDATE observations SET segment=2')
 fail('scope_change_in_tx',lambda:src.snapshots(p,b,epoch,prior,cut=2000,required_after=1000),'SOURCE_SESSION_CHANGED')
res={'status':'PASS_SYNTHETIC_FRESH_CUT_CONTROLS','checks':len(checks),'passed':checks,'actual_source_reads':0,'new_ws':0,'new_get':0,'real_orders':0,'financial_evidence':'NOT_EVALUATED','source_transaction_fixture_only':True,'payload_conversion_stubbed':True}
with (root/'technical.json').open('x') as f:json.dump(res,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(res,sort_keys=True))
