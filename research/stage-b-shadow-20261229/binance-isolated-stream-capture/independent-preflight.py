import ast,json,hashlib,stat,sys,random,ssl
from decimal import Decimal,InvalidOperation
from pathlib import Path
R=Path(__file__).resolve().parent;OLD=R.parent/'df-fr-binance-ws-diagnostic-r2-20261229-private'/'capture.py';CD=R.parent/'df-fr-binance-rest-clock-diagnostic-20261229-private';CP=R.parent/'df-fr-binance-rest-clock-code-20261229-private'/'clock-diagnostic.py'
checks=0
def ck(v):
 global checks
 checks+=1
 if not v:raise AssertionError
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
try:
 p=read(R/'protocol.json');l=read(R/'lock.json');c=read(R/'controls.json')
 ck(sha(R/'capture.py')==l['code_sha256']);ck(sha(R/'protocol.json')==l['protocol_sha256']);ck(sha(OLD)==p['strict_sha256'])
 ck(l['locked_ms']==1798541737457 and p['connections']==1 and p['max_seconds']==150 and p['max_closed_records']==2 and p['no_retry'] and p['private_only'] and p['strict_rejection_is_sticky'] and p['scope']=='QUARANTINED_CLOCK_UNCERTAIN' and not p['economic_scoring'] and not p['decision_eligible'] and p['formal_qualification']=='NOT_EVALUATED' and p['real_orders']==p['virtual_fills']==0)
 ck(c['checks']==8 and c['connections']==0 and c['economic_scoring'] is False)
 ck(stat.S_IMODE(R.stat().st_mode)==0o700)
 ck(not (R/'quarantine.private.jsonl').exists() and not (R/'technical.json').exists())
 def compile_defs(path,names,extra,constants=()):
  t=ast.parse(path.read_text());defs=[x for x in t.body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in names or isinstance(x,ast.Assign) and any(isinstance(a,ast.Name) and a.id in constants for a in x.targets)]
  exec(compile(ast.Module(body=defs,type_ignores=[]),'synthetic-static-definitions','exec'),extra);return t
 from types import SimpleNamespace
 base={'json':json,'Decimal':Decimal,'InvalidOperation':InvalidOperation,'LOCK_MS':1798541240380,'MAX_DELTA':15000}
 old=compile_defs(OLD,['need','ContractError','safe_json','validate','contiguous'],base,['ERRORS'])
 env={'json':json,'Decimal':Decimal,'InvalidOperation':InvalidOperation,'SCOPE':'QUARANTINED_CLOCK_UNCERTAIN'}
 q=compile_defs(R/'capture.py',['structural','newstate','observe','closed_pair'],env)
 m=SimpleNamespace(**base);obs=env['observe'];pair=env['closed_pair'];mk=env['newstate']
 def wire(t,e,x=True):return json.dumps({'e':'kline','E':e,'s':'SOLUSDT','k':{'t':t,'T':t+59999,'s':'SOLUSDT','i':'1m','x':x,'o':'1','h':'2','l':'1','c':'2','v':'5','q':'6'}})
 lock=120001;connect=170000;t=180000
 s=mk();a=obs(m,s,wire(t,t+60000),t+60010,200,connect,100,100,1,lock);b=obs(m,s,wire(t+60000,t+120000),t+120010,300,connect,100,200,2,lock)
 ck(pair(m,[a,b]) and s['all_passed'] and s['strict_qualified_closed']==2)
 for z in [a,b]:
  ck(z['scope']=='QUARANTINED_CLOCK_UNCERTAIN' and z['decision_eligible'] is False and z['formal_qualification']=='NOT_EVALUATED' and z['economic_scoring'] is False and z['real_orders']==0 and z['schema']=='df-fr/private-quarantine-observation/v1')
 s=mk();ck(obs(m,s,wire(t,t+10,False),t+9,150,connect,100,100,1,lock) is None and not s['all_passed'])
 a=obs(m,s,wire(t,t+60000),t+60010,200,connect,100,150,2,lock);b=obs(m,s,wire(t+60000,t+120000),t+120010,300,connect,100,200,3,lock)
 ck(pair(m,[a,b]) and s['strict_qualified_closed']==2 and not s['all_passed'] and s['reject_counts']=={'EVENT_AFTER_LOCAL_RECEIVE':1})
 for z,rx,mono,err in [(wire(t,t+60000),t+60010,100,'RECEIVE_SEQUENCE'),(wire(t,t+59998),t+60010,200,'CLOSED_EVENT_BEFORE_END'),(wire(t,t+60000).replace('SOLUSDT','BAD'),t+60010,200,'SYMBOL'),('{',t+60010,200,'JSON_PARSE')]:
  try:obs(m,mk(),z,rx,mono,connect,100,150,1,lock)
  except m.ContractError as e:ck(e.code==err)
  else:raise AssertionError
 s=mk();x=obs(m,s,wire(120000,180000),180010,200,connect,100,100,1,lock)
 ck(x['decision_eligible'] is False and s['strict_qualified_closed']==0 and x is not None)
 s=mk();a=obs(m,s,wire(t,t+60000),t+60010,200,connect,100,100,1,lock);b=obs(m,s,wire(t+120000,t+180000),t+180010,300,connect,100,200,2,lock)
 ck(not pair(m,[a,b]))
 calls=[x for x in ast.walk(q) if isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute)]
 ck(sum(x.func.attr=='create_connection' for x in calls)==1 and sum(x.func.attr=='recv' for x in calls)==1 and sum(x.func.attr=='shutdown' for x in calls)==1 and not any(x.func.attr in ('send','reconnect') for x in calls))
 ck(not any(isinstance(x,ast.ImportFrom) and any('worker' in a.name or 'registry' in a.name or 'faber' in a.name for a in x.names) for x in ast.walk(q)))
 cp=read(CD/'protocol.json');cr=read(CD/'technical-receipt.json');ck(sha(CP)==cp['code_sha256'] and cp['max_gets']==1 and cp['no_timestamp_modification'] and cp['no_raw_server_time_persisted_or_output'] and cp['no_ws'])
 ck(cr['request_success'] and cr['requests_attempted']==1 and cr['http']==200 and cr['rtt_bracket_usable'] and cr['source_offset_interval_contains_zero'] and cr['interval_width_category']=='LE_1000MS' and cr['ws_event_clock_equivalence']=='NOT_ESTABLISHED' and cr['calibration_authority']=='NOT_GRANTED')
 ck(cr['source_values_persisted']==cr['source_values_output']==cr['market_data_requests']==cr['ws_connections']==cr['real_orders']==0)
 e={};compile_defs(CP,['need','classify'],e,['Q','WALL_MONO_TOL','MAX_RTT']);g=e['classify'];Q=10**6;t0=1700000000000;rng=random.Random(172)
 for _ in range(1000):
  duration=rng.randrange(1,2501);s=t0+rng.randrange(-1000,3500)
  u=t0*Q;v=(t0+duration)*Q;z=g((0,u,100),(duration*Q,v,duration*Q+100),s)
  lo=s-t0-duration-1;hi=s-t0+1
  if duration*Q+100<=2*10**9:
   ck(z['rtt_bracket_usable'] and z['source_offset_interval_contains_zero']==(lo<=0<=hi) and z['source_clock_ahead_strict_bound']==(lo>0) and z['source_clock_behind_strict_bound']==(hi<0))
  else:ck(not z['rtt_bracket_usable'] and z['source_offset_interval_contains_zero'] is None)
 out={'status':'PASS_SCOPED_QUARANTINE_STATIC_PREFLIGHT','checks':checks,'code_sha256':sha(R/'capture.py'),'protocol_sha256':sha(R/'protocol.json'),'network_connections':0,'clock_rest_receipt_recomputed_from_raw':False,'strict_clock_hold_preserved':True,'prelock_source_label_may_be_quarantined_not_qualified':True,'economic_scoring':False,'real_orders':0,'data_values_output':0}
 with (R/'independent-preflight.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
except Exception:
 print(json.dumps({'status':'HOLD_SCOPED_PREFLIGHT','checks':checks,'network_connections':0}));sys.exit(1)

