'''Independent static and synthetic tests. No actual source database is opened.'''
import ast,copy,hashlib,json,os,sqlite3,sys,tempfile,types
from pathlib import Path
R=Path.home()/'df-fr-autonomous-lane03-observer-long-r1r2-20261230-private'
P=R.parent/'df-fr-autonomous-lane03-observer-long-r1r1-20261230-private'
sys.path.insert(0,str(R));import observer as O
checks=[]
def ck(name,x):
 assert x,name
 checks.append(name)
def fail(name,call,reason):
 try:call()
 except ValueError as e:ck(name,str(e)==reason)
 else:raise AssertionError(name)
for path,h in [(P/'observer.py','475995e88449be099e673044b5f8d21a276bf5d88e14308dea1ea04b6dd88107'),(R/'observer.py','9bdc459c002089fb0f1c9465a1f21cffa523532e7470dee6a6d20cc4593ae44d'),(R/'controls.py','12713b509d398d7c4024caf28f61dd672b77cfc8c9b3fc0ef8719a7cffc1b4f7'),(R/'technical.json','bb8189a9639a4ffb03945bfc8c8c7a35d195105e11ea7c55130ff28cbf905da8')]:ck('pin_'+path.parent.name+'_'+path.name,O.h(path)==h)
def nodes(p):
 return {x.name:ast.dump(x,include_attributes=False) for x in ast.parse(p.read_text()).body if isinstance(x,ast.FunctionDef)}
a,b=nodes(P/'observer.py'),nodes(R/'observer.py')
ck('function_deltas_exact',a.keys()==b.keys() and {k for k in a if a[k]!=b[k]}=={'pending_ticket','wait_next','causal_category','auth'})
ck('no_actual_authorization_or_run',not (R/'authorization.json').exists() and not (R/'native-run-private').exists())
# Distinct synthetic timeline and metadata shape. Negative cases are tested
# through pinned SQL snapshot function where relevant, not a source substitute.
clock=types.SimpleNamespace(monotonic_ns=lambda:5000,sleep=lambda _:None)
O.time=clock
src=O.source_module()
g=src.snapshots.__globals__;g['time']=clock
converted=[]
def converter(r,b,gen,seg,i):
 assert r[-1] is not None
 converted.append(i)
 return {'source_index':r[5],'seq':r[0],'witness':r[-1],'event':{'received_mono_ns':r[6],'open_ms':r[1],'event_ms':r[2],'record_index':i}}
g['check_row']=converter
old={'generation':7,'segment':9,'next_source_index':2,'offset':0,'rows':[{'source_index':1,'seq':40,'witness':2200,'event':{'open_ms':180000,'event_ms':240007}}]}
base=(41,240000,300009,7,9,2,3100,3500)
def mod(i,v):
 r=list(base);r[i]=v;return tuple(r)
def call(r=base,cut=3300,now=4000,after=3000):
 clock.monotonic_ns=lambda:now
 return O.pending_ticket([r],7,9,2,2,old,after,cut)
T=call()
ck('non_null_ticket_only',T['observed_after_cut_witness']==3500 and 'rows' not in T)
ck('null_ticket_matches_prior_contract',call(mod(7,None))=={'pending_witness':T['pending_witness']})
fail('wrong_segment',lambda:call(mod(4,8)),'PENDING_NOT_EXACT_NEXT_TAIL')
fail('wrong_index',lambda:call(mod(5,3)),'PENDING_NOT_EXACT_NEXT_TAIL')
fail('wrong_generation',lambda:call(mod(3,8)),'PENDING_NOT_EXACT_NEXT_TAIL')
fail('earlier_seq',lambda:call(mod(0,40)),'PENDING_SOURCE_GAP_OR_ORDER')
fail('wrong_open',lambda:call(mod(1,240001)),'PENDING_SOURCE_GAP_OR_ORDER')
fail('earlier_event',lambda:call(mod(2,240007)),'PENDING_SOURCE_GAP_OR_ORDER')
fail('late_prior_lock',lambda:call(after=3100),'PENDING_LATE_DECISION')
fail('future_receive',lambda:call(now=3099),'SOURCE_WITNESS_PENDING_TIMEOUT_HOLD')
fail('after_cut_future_clock',lambda:call(now=3499),'SOURCE_WITNESS_AFTER_CUT_HOLD')
fail('equal_cut',lambda:call(cut=3500),'SOURCE_WITNESS_AFTER_CUT_HOLD')
fail('equal_receive',lambda:call(mod(7,3100)),'SOURCE_WITNESS_ORDER_HOLD')
fail('non_integer_witness',lambda:call(mod(7,3500.5)),'SOURCE_WITNESS_ORDER_HOLD')
fail('expired_receive',lambda:call(now=3100+O.MAX_PENDING_WITNESS_NS+1),'SOURCE_WITNESS_PENDING_TIMEOUT_HOLD')
fail('multiple_bad_rows',lambda:O.pending_ticket([base,base],7,9,2,2,old,3000,3300),'MULTIPLE_OR_PRIOR_WITNESS_HOLD')
def met():return {'pending_witness_rows_seen':0,'pending_witness_rows_resolved':0,'pending_witness_polls':0}
def tick(seq):
 i=iter(seq);clock.monotonic_ns=lambda:next(i)
result={'generation':7,'segment':9,'offset':0,'next_source_index':3,'rows':[{'source_index':2,'seq':41,'witness':3500,'event':{'received_mono_ns':3100,'open_ms':240000,'event_ms':300009}}]}
def mock(items,clocks):
 tick(clocks);it=iter(items);return O.wait_next(types.SimpleNamespace(LANE=R,snapshots=lambda *a,**kw:next(it)),{}, {},old,3000,lambda:None,met())
for f in ('received_mono_ns','open_ms','event_ms'):
 b=copy.deepcopy(result);b['rows'][0]['event'][f]+=1
 fail('fresh_changed_'+f,lambda:mock([T,b],[3300,4000,4100,4200]),'PENDING_RESOLUTION_ID_CHANGED')
for f in ('source_index','seq'):
 b=copy.deepcopy(result);b['rows'][0][f]+=1
 fail('fresh_changed_'+f,lambda:mock([T,b],[3300,4000,4100,4200]),'PENDING_RESOLUTION_ID_CHANGED')
b=copy.deepcopy(result);b['rows'][0]['witness']=3501
fail('fresh_witness_mutation',lambda:mock([T,b],[3300,4000,4100,4200]),'PENDING_WITNESS_CHANGED')
fail('observed_row_disappeared',lambda:mock([T,None],[3300,4000,4100]),'PENDING_ROW_DISAPPEARED')
null=call(mod(7,None))
fail('regress_nonnull_to_null',lambda:mock([T,null],[3300,4000,4100]),'PENDING_WITNESS_CHANGED')
ck('null_then_fresh_resolves',mock([null,result],[3300,4000,4100,4200])==result)
B={'scope':'fixture','source':'fixture'};epoch={'start_mono_ns':1}
with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as td:
 p=Path(td)/'live.sqlite'
 with sqlite3.connect(p) as db:
  db.executescript('''PRAGMA application_id=0x4446524a;PRAGMA user_version=1;
 CREATE TABLE meta(singleton,scope,source);INSERT INTO meta VALUES(1,'fixture','fixture');
 CREATE TABLE sessions(generation,state,connected_mono);INSERT INTO sessions VALUES(7,'ACTIVE',20);
 CREATE TABLE segments(generation,segment,state,last_index);INSERT INTO segments VALUES(7,9,'ACTIVE',2);
 CREATE TABLE observations(seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono);
 INSERT INTO observations VALUES(40,180000,240007,7,9,1,2000,'mock','mock','mock',2200);
 INSERT INTO observations VALUES(41,240000,300009,7,9,2,3100,'mock','mock','mock',3500);''')
 os.chmod(p,0o600)
 clock.monotonic_ns=lambda:4000
 ck('actual_sql_returns_ticket_without_payload_conversion',src.snapshots(p,B,epoch,old,cut=3300,required_after=3000)==T and converted==[])
 c=src.snapshots(p,B,epoch,old,cut=3500,required_after=3000)
 ck('actual_sql_fresh_cut_converts_exact_one',c['rows'][0]['witness']==3500 and converted==[2])
 tick([3300,4000,4050,4100,4200])
 M=met()
 out=O.wait_next(types.SimpleNamespace(LANE=p.parent,snapshots=src.snapshots),B,epoch,old,3000,lambda:None,M)
 ck('fresh_transaction_and_observed_witness_metrics',out['rows'][0]['witness']==3500 and M=={'pending_witness_rows_seen':1,'pending_witness_rows_resolved':1,'pending_witness_polls':1,'after_cut_rows_seen':1,'after_cut_rows_resolved':1} and converted==[2,2])
 with sqlite3.connect(p) as db:db.execute('UPDATE observations SET witness_mono=3600 WHERE record_index=1')
 clock.monotonic_ns=lambda:4000
 fail('multiple_bad_real_sql',lambda:src.snapshots(p,B,epoch,old,cut=3300,required_after=3000),'MULTIPLE_OR_PRIOR_WITNESS_HOLD')
 with sqlite3.connect(p) as db:db.execute('UPDATE observations SET witness_mono=2200 WHERE record_index=1');db.execute("UPDATE sessions SET state='HOLD'")
 fail('source_hold_real_sql',lambda:src.snapshots(p,B,epoch,old,cut=3800,required_after=3000),'HISTORICAL_HOLD')
 with sqlite3.connect(p) as db:db.execute("UPDATE sessions SET state='ACTIVE'");db.execute('UPDATE segments SET last_index=3');db.execute("INSERT INTO observations VALUES(42,300000,360010,7,9,3,3700,'mock','mock','mock',3800)")
 fail('no_catchup_real_sql',lambda:src.snapshots(p,B,epoch,old,cut=3900,required_after=3000),'SOURCE_ADVANCED_BEYOND_NEXT')
ck('activation_absent_after',not (R/'authorization.json').exists() and not (R/'native-run-private').exists())
res={'status':'PASS_INDEPENDENT_R1R2_FRESH_CUT_ENGINEERING_ONLY','checks':len(checks),'checks_passed':checks,'actual_source_reads':0,'new_requests':0,'actual_activation':'NOT_RUN','financial_evidence':'NOT_EVALUATED','synthetic_sql_payload_stubbed':True,'historical_exact_cut':'NOT_RECORDED'}
print(json.dumps(res,sort_keys=True))
