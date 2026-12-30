"""Native original WSL synthetic-only entry; no network and no private market read."""
import ast,json,hashlib,os,sqlite3,sys,time,subprocess
from pathlib import Path
from decimal import Decimal,InvalidOperation
import writer,consumer as C
R=Path(__file__).resolve().parent;N=writer.BASE
sys.path.insert(0,str(N));import shared_bridge as B
J=writer.build(R)
pins={'shared_bridge.py':'e5e6eca28a377fe9e9292ad9902f99c76ad00514edf9295f4c730fabf691cf74','capture.py':'4bcc7e9380e7a1b3fa449b90a4d2f8d774000da24961c69e3fe678cb2455d0b3','parser.py':'f7b44eea4418b804c6660ae383a049110151671afae66ebcaac6e87a1da69ab6'}
assert all(hashlib.sha256((N/p).read_bytes()).hexdigest()==h for p,h in pins.items())
ns={'json':json,'Decimal':Decimal,'InvalidOperation':InvalidOperation}
nodes=[]
for node in ast.parse((N/'capture.py').read_text()).body:
 if isinstance(node,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='ERRORS' for x in node.targets):nodes.append(node)
 if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name in ('ContractError','need','safe_json'):nodes.append(node)
exec(compile(ast.Module(body=nodes,type_ignores=[]),'pinned','exec'),ns)
exec(compile((N/'parser.py').read_text(),'pinned','exec'),ns)
T=1700000040000
route=B.BoundRoute('SYNTH-AUTO',('SPOT','FIXAUTO'),'fixture:SPOT:FIXAUTO','FIXAUTO','fixauto@kline_1m',ns['validate'],ns['safe_json'],lambda raw:raw.get('s')=='FIXAUTO')
def wire(i,v):
 t=T+i*60000
 k={'s':'FIXAUTO','t':t,'T':t+59999,'i':'1m','x':True,'o':str(v['open']),'h':str(v['high']),'l':str(v['low']),'c':str(v['close']),'v':str(v['base_qty']),'q':'1'}
 return json.dumps({'stream':route.stream,'data':{'e':'kline','E':t+60000,'s':'FIXAUTO','k':k}})
def clock():return time.monotonic_ns(),time.time_ns(),0
def q(p,query):
 with J.opened(p,'ro',source=route.source) as db:return db.execute(query).fetchall()
def make(p):J.init(p,'SYNTHETIC_CONTROL',128,source=route.source)
def open_writer(p):return route.writer(J,p,*clock())
def observe(w,i,v,hook=None):
 return w.observe(wire(i,v),time.time_ns(),time.monotonic_ns(),C.advance,hook=hook)
def ck(name,ok):
 if not ok:raise AssertionError(name)
 checks.append(name)
if sys.argv[1:]:
 mode=sys.argv[1];p=R/'crash.sqlite'
 with open_writer(p) as w:
  def hook(stage):
   if stage==mode:os._exit(77)
  observe(w,0,C.r3.fixture(3031,1)[0],hook)
 raise SystemExit(99)
checks=[];p=R/'native.sqlite';make(p);start=time.perf_counter()
rows=C.r3.fixture(3031,74)
with open_writer(p) as w:
 bridge=B.SharedReceiveBridge([B.Lane(route,w,C.advance)],ns['safe_json'])
 for i,v in enumerate(rows):
  a=bridge.receive_once(lambda:wire(i,v))
  if a['status']!='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER':raise AssertionError(('writer_hold',i,a['status']))
 # Analyze our synthetic-only output locally, emit technical counts only.
 raw=q(p,'SELECT record_index, receipt,received_mono,witness_mono FROM observations ORDER BY record_index')
 ck('all source commits and witnesses',len(raw)==74 and all(n>rx for _,_,rx,n in raw))
 decoded=[json.loads(x[1]) for x in raw]
 st=json.loads(q(p,'SELECT consumer_state FROM segments WHERE state="ACTIVE"')[0][0]);d=[x['decision'] for x in decoded if x['decision']]
 z=[x['settlement'] for x in decoded if x['settlement']]
 ck('all decision origins lock after warmup',len(d)==25 and all(x['lock']['origin']>=50 and x['lock']['witness'] is None for x in d))
 ck('all settlement two future consecutive closes',len(z)==23 and all(x['reference_start']==x['origin']+1 and x['reference_end']==x['origin']+2 and raw[x['origin']-1][3]<raw[x['reference_start']-1][2]<raw[x['reference_end']-1][2] for x in z))
 ck('all locks and receipts persisted',all(x['lock']['id']==z0['lock_id'] for x,z0 in zip(d,z)))
 pop=st['population'];children=sum(x['parent'] is not None for x in pop.values())
 ck('parent-derived actual candidates',len(pop)>=4 and children>0)
 ck('multivariate current state consumption',max(x['features_used'] for x in d)>=2)
 ck('feedback exists with causal origin',len(st['feedback'])>0 and all(x['origin']>=50 for x in st['feedback']))
 tech=C.paired.technical(st['paired']);ck('paired controls shares cohort',tech['closed_decisions']==len(z) and tech['arm_count']==5)
 ck('no real orders/fills',all(x['real_orders']==x['actual_fills']==0 for x in decoded))
 ck('whole bounded state under existing cap',len(J.enc(st))<J.MAX_STATE)
 ck('duplicate does not recompute',bridge.receive_once(lambda:wire(73,rows[-1]))['status']=='REPLAY_NO_RECOMPUTE')
 ck('gap resets state without prior settlement',bridge.receive_once(lambda:wire(75,rows[-1]))['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
 ck('gap raw journal states',q(p,'SELECT state,last_index FROM segments')==[('GAP',74),('ACTIVE',1)])
 gap=json.loads(q(p,'SELECT consumer_state FROM segments WHERE state="ACTIVE"')[0][0])
 ck('gap no cross segment state',len(gap['rows'])==1 and not gap['pending'] and not gap['feedback'] and not gap['population'])
with open_writer(p) as w:
 ck('new process generation starts new independent scope',observe(w,76,rows[-1])['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
 st2=json.loads(q(p,'SELECT consumer_state FROM segments WHERE state="ACTIVE"')[0][0])
 ck('new generation no carried strategies or fabricated returns',len(st2['rows'])==1 and not st2['pending'] and not st2['feedback'])
ck('closed db integrity',q(p,'PRAGMA integrity_check')==[('ok',)] and q(p,'SELECT COUNT(*) FROM observations')==[(76,)] and q(p,'SELECT COUNT(witness_mono) FROM observations')==[(76,)])
# One actual abrupt process after transaction but before witness: do not fabricate prior authority.
cr=R/'crash.sqlite';make(cr)
x=subprocess.run([sys.executable,__file__,'after_commit'],capture_output=True,timeout=20)
ck('process exit after commit before witness',x.returncode==77 and q(cr,'SELECT COUNT(*),COUNT(witness_mono) FROM observations')==[(1,0)])
with open_writer(cr) as w:
 ck('crash previous generation fenced',q(cr,'SELECT state FROM sessions WHERE generation=1')==[('INTERRUPTED',)])
 ck('replayed source no new witness',observe(w,0,C.r3.fixture(3031,1)[0])['status']=='REPLAY_NO_RECOMPUTE')
 ck('new generation independent fresh observation',observe(w,1,rows[1])['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
ck('crash DB integrity',q(cr,'PRAGMA integrity_check')==[('ok',)] and q(cr,'SELECT COUNT(*),COUNT(witness_mono) FROM observations')==[(2,1)])
result={'status':'PASS_MINUTE_SYNTHETIC_NATIVE_WRITER_CONSUMER_BRIDGE','checks':len(checks),'check_ids':checks,'witnessed_source_rows':76,'decision_locks':len(d),'settlements':len(z),'new_candidates':len(pop),'parent_derived':children,'candidate_feedback':len(st['feedback']),'maximum_selected_features':max(x['features_used'] for x in d),'state_bytes':len(J.enc(st)),'state_mutations':sum('state_mutation' in x for x in d),'paired':tech,'duration_sec':round(time.perf_counter()-start,3),'actual_network_requests':0,'real_orders':0,'live_market_execution':'NOT_RUN','qualification':'NOT_EVALUATED'}
with (R/'technical.json').open('x') as f:json.dump(result,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(result,sort_keys=True))
