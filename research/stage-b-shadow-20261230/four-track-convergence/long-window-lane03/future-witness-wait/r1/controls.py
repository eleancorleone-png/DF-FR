"""Narrow actual SQLite two-transaction synthetic witness-race control, no network."""
import ast,json,os,sys,time,types,sqlite3,hashlib
from pathlib import Path
from decimal import Decimal,InvalidOperation
import observer as O
os.umask(0o077);R=Path(__file__).resolve().parent;D=R/'witness-race-controls';D.mkdir(mode=0o700)
N=Path('/home/northstarlab/df-fr-market-scale-native-20261230-synthetic');BR=O.BR
assert O.h(BR/'writer.py')=='6513f54ee857a35f88b3b5f843e637b75eff651556d1314aabfaef0c6139abc9'
sys.path.insert(0,str(BR));import writer
assert O.h(N/'shared_bridge.py')=='e5e6eca28a377fe9e9292ad9902f99c76ad00514edf9295f4c730fabf691cf74'
assert O.h(N/'capture.py')=='4bcc7e9380e7a1b3fa449b90a4d2f8d774000da24961c69e3fe678cb2455d0b3'
assert O.h(N/'parser.py')=='f7b44eea4418b804c6660ae383a049110151671afae66ebcaac6e87a1da69ab6'
sys.path.insert(0,str(N));import shared_bridge as B
ns={'json':json,'Decimal':Decimal,'InvalidOperation':InvalidOperation}
nodes=[]
for node in ast.parse((N/'capture.py').read_text()).body:
 if isinstance(node,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='ERRORS' for x in node.targets):nodes.append(node)
 if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name in ('ContractError','need','safe_json'):nodes.append(node)
exec(compile(ast.Module(body=nodes,type_ignores=[]),'fixed','exec'),ns)
exec(compile((N/'parser.py').read_text(),'fixed','exec'),ns)
J=writer.build(D);F=O.source_module();p=D/'fixture.sqlite';T=1700000040000
r=B.BoundRoute('SYNTH-RACE',('SPOT','FIXRACE'),'fixture:SPOT:FIXRACE','FIXRACE','fixrace@kline_1m',ns['validate'],ns['safe_json'],lambda raw:raw.get('s')=='FIXRACE')
J.init(p,'SYNTHETIC_CONTROL',100,source=r.source)
def wire(i):
 t=T+i*60000;k={'s':r.symbol,'t':t,'T':t+59999,'i':'1m','x':True,'o':'1','h':'2','l':'1','c':'2','v':'3','q':'4'}
 return json.dumps({'stream':r.stream,'data':{'e':'kline','E':t+60000,'s':r.symbol,'k':k}})
def advance(state,event):
 return {'state':{'count':event['record_index']},'receipt':{'record_index':event['record_index'],'real_orders':0,'virtual_fills':False,'decision_eligible':False}}
def observe(w,i,hook=None):return w.observe(wire(i),time.time_ns(),time.monotonic_ns(),advance,hook=hook)
checks=[]
def ck(s,x):
 if not x:raise AssertionError(s)
 checks.append(s)
def ref(s,fn,why):
 try:fn()
 except ValueError as e:assert str(e)==why,(why,str(e));checks.append(s)
 else:raise AssertionError(s)
b={'scope':'SYNTHETIC_CONTROL','source':r.source,'identity':{'symbol':r.symbol}}
cn=time.monotonic_ns();epoch={'start_mono_ns':cn-1};holder={}
with r.writer(J,p,cn,time.time_ns(),0) as w:
 ck('prior source row durably witnessed',observe(w,0)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
 with J.opened(p,'ro',source=r.source) as db:
  prior=db.execute('SELECT seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono FROM observations').fetchone()
 source_prior=F.check_row(prior,b,1,1,1)
 start={'generation':1,'segment':1,'offset':0,'rows':[source_prior],'next_source_index':2}
 after=time.monotonic_ns()
 def hook(stage):
  if stage=='after_commit':
   cut=time.monotonic_ns()
   ticket=F.snapshots(p,b,epoch,start,cut=cut,required_after=after)
   ck('real committed source row NULL witness returns wait-only ticket',set(ticket)=={'pending_witness'} and ticket['pending_witness']['source_index']==2)
   holder['ticket']=ticket
   with J.opened(p,'ro',source=r.source) as db:
    raw=db.execute('SELECT seq,open_ms,event_ms,generation,segment,record_index,received_mono,witness_mono FROM observations ORDER BY seq DESC LIMIT 1').fetchone()
   ref('late prior observer refuses pending next',lambda:O.pending_ticket([raw],1,1,2,2,start,raw[6],cut),'PENDING_LATE_DECISION')
   ref('more than one bad witness fails closed',lambda:O.pending_ticket([raw,raw],1,1,2,2,start,after,cut),'MULTIPLE_OR_PRIOR_WITNESS_HOLD')
   ref('wrong segment/index fails closed',lambda:O.pending_ticket([raw],1,1,3,2,start,after,cut),'PENDING_NOT_EXACT_NEXT_TAIL')
   bad=list(raw);bad[1]+=60000;ref('pending gap fails closed',lambda:O.pending_ticket([tuple(bad)],1,1,2,2,start,after,cut),'PENDING_SOURCE_GAP_OR_ORDER')
   bad=list(raw);bad[-1]=cut+1;ref('after-cut witness remains HOLD not relabeled',lambda:O.pending_ticket([tuple(bad)],1,1,2,2,start,after,cut),'SOURCE_WITNESS_AFTER_CUT_HOLD')
 ck('source writer commits separate actual witness',observe(w,1,hook)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
 nxt=F.snapshots(p,b,epoch,start,cut=time.monotonic_ns(),required_after=after)
 ck('same exact tail admitted only after durable witness',O.ticket_for(nxt)==holder['ticket']['pending_witness'] and nxt['rows'][0]['witness']>nxt['rows'][0]['event']['received_mono_ns'])
 vals=iter([holder['ticket'],nxt]);metrics={'pending_witness_rows_seen':0,'pending_witness_rows_resolved':0,'pending_witness_polls':0}
 adapter=types.SimpleNamespace(LANE=D,snapshots=lambda *_,**__:next(vals))
 ck('bounded wait loop matches pending identity then verified row',O.wait_next(adapter,b,epoch,start,after,lambda:None,metrics)==nxt and metrics=={'pending_witness_rows_seen':1,'pending_witness_rows_resolved':1,'pending_witness_polls':1})
 vals=iter([holder['ticket'],None]);adapter=types.SimpleNamespace(LANE=D,snapshots=lambda *_,**__:next(vals))
 ref('committed pending row disappearance terminal',lambda:O.wait_next(adapter,b,epoch,start,after,lambda:None,dict.fromkeys(metrics,0)),'PENDING_ROW_DISAPPEARED')
 bad=copy.deepcopy(nxt) if False else json.loads(json.dumps(nxt));bad['rows'][0]['seq']+=1
 vals=iter([holder['ticket'],bad]);adapter=types.SimpleNamespace(LANE=D,snapshots=lambda *_,**__:next(vals))
 ref('pending identity change terminal',lambda:O.wait_next(adapter,b,epoch,start,after,lambda:None,dict.fromkeys(metrics,0)),'PENDING_RESOLUTION_ID_CHANGED')
 ck('safe diagnostic known category only',O.causal_category(ValueError('PENDING_LATE_DECISION'))=='PENDING_LATE_DECISION' and O.causal_category(ValueError('private freeform detail'))=='UNKNOWN_EXCEPTION_HOLD' and O.causal_category(sqlite3.OperationalError('private path'))=='SQLITE_IO_OR_PROTOCOL_HOLD')
result={'status':'PASS_NARROW_SYNTHETIC_SQLITE_WITNESS_RACE','checks':len(checks),'check_ids':checks,'actual_source_reads':0,'new_ws':0,'new_get':0,'real_orders':0,'previous_actual_hold_trigger':'UNKNOWN_NOT_RECORDED','null_tail_race':'DEMONSTRATED_IN_SYNTHETIC_SAME_STRUCTURE_WRITER'}
F.store(D,'technical.json',result);print(json.dumps(result,sort_keys=True))
