import hashlib,json,sqlite3,importlib.util,sys,copy,random
from pathlib import Path
from fractions import Fraction as F
R=Path(__file__).resolve().parent;B=R.parent/'df-fr-mature-daily-prototypes-20261229-private'
n=0
def ck(v):
 global n
 n+=1
 if not v:raise AssertionError
def sh(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rd(p):return json.loads(p.read_bytes())
try:
 a=rd(R/'archive-allowlist.json');ck(sh(R/'archive-allowlist.json')=='f1196906'+sh(R/'archive-allowlist.json')[8:])
 for f in a:ck(sh(R/f['name'])==f['sha256'] and (R/f['name']).stat().st_size==f['bytes'])
 m=rd(R/'prototype-material.json');ck(sh(R/'prototype-material.json')=='e66128917b85f329b3cfd05154ea09cc7a4c52aac31269af7a7bc5fb03e4e44e')
 t=rd(B/'technical-receipt.json');ck(t['worker_attempted']==1 and t['registry_refused'] is True)
 db=B/'task.sqlite';old=sh(db)
 with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as c:
  ck(c.execute('pragma integrity_check').fetchone()[0]=='ok')
  z=c.execute('select result from receipts').fetchall();ck(len(z)==1)
  q=json.loads(z[0][0]);rows=q['result']['candidates'];ck(len(rows)==6 and len(m['entries'])==6)
  rmap={x['candidate_id']:x for x in rows}
  for x in m['entries']:
   y=rmap[x['candidate_id']];ck(all(x[k]==y[k] for k in ('mechanism','parent_id','role','target_risk_fraction')))
   ck(x['timeframe_seconds']==86400 and x['minimum_closed_warmup']==23 and x['active_sol_daily']=='HOLD_NO_MATCHING_SOURCE' and x['perpetual']=='HOLD_FUNDING_MARGIN_EXECUTION_DOMAIN' and x['qualification']=='NOT_EVALUATED')
 ck(sh(db)==old)
 tech=rd(R/'routing-technical.json');ck(tech['cases']['current_sol_1m']['status']=='HOLD_TIMEFRAME_MISMATCH' and tech['cases']['future_daily_without_consumer']['status']=='HOLD_REAL_DAILY_CONSUMER_ABSENT' and tech['cases']['perpetual']['status']=='HOLD_UNSUPPORTED_ECONOMIC_DOMAIN')
 ck(tech['cases']['legacy_local_daily']['candidate_count']==6 and tech['economic_scoring'] is False and tech['current_live_service_connected'] is False)
 ck(rd(R/'warmup-controls-r1.json')['checks']==188)
 def load(name,path):
  sp=importlib.util.spec_from_file_location(name,path);obj=importlib.util.module_from_spec(sp);sp.loader.exec_module(obj);return obj
 w=load('warm',R/'daily-warmup.py');s=load('old_signal',B/'daily_signal.py')
 rng=random.Random(151);d=86400000;start=500*d
 b={'source_id':'COLD.SYNTHETIC','symbol':'TEST','timeframe_seconds':86400,'warmup_start_open_ms':start,'warmup_end_exclusive_ms':start+23*d,'observation_session_start_mono_ns':100}
 st=w.fresh(b);arr=[];last=100
 for i in range(33):
  c=max(10,last+rng.randrange(-11,12));ohlc=(F(last),F(max(c,last)+1),F(min(c,last)-1),F(c));arr.append(ohlc);last=c
  e={**{k:b[k] for k in ('source_id','symbol','timeframe_seconds')},'open_ms':start+i*d,'end_exclusive_ms':start+(i+1)*d,'closed':True,'ohlc':list(map(str,ohlc)),'phase':'EXPOSED_PREHEAT' if i<23 else 'SYNTHETIC_OBSERVATION','received_mono_ns':None if i<23 else 200+i}
  st,out=w.advance(st,e)
  if i<23:ck(out['research_signals'] is None)
  else:
   q=s.signal(arr)[-1]
   ck(out['research_signals']=={'TV_ST10_3':q[0],'DONCHIAN20':q[2]} and out['earliest_reference_mark_open_ms']==e['end_exclusive_ms']+d and out['decision_eligible'] is False)
  st=json.loads(json.dumps(st))
 ck(st['warmup_count']==23 and st['observed_count']==10)
 for k,v in [('source_id','WRONG'),('symbol','WRONG'),('timeframe_seconds',60)]:
  bad={**e,'open_ms':e['open_ms']+d,'end_exclusive_ms':e['end_exclusive_ms']+d,'received_mono_ns':e['received_mono_ns']+1,k:v}
  before=copy.deepcopy(st)
  try:w.advance(st,bad)
  except ValueError:ck(st==before)
  else:raise AssertionError
 report={'status':'PASS_INDEPENDENT_DAILY_MATERIAL_AND_WARMUP_ONLY','checks':n,'candidate_identity_matches':6,'new_synthetic_preheat_bars':23,'new_synthetic_observation_bars':10,'live_service_connected':False,'real_market_data_reads':0,'market_requests':0,'real_orders':0,'economic_values_output':0,'formal_qualification':'NOT_EVALUATED'}
 with (R/'independent-material-cold.json').open('x') as f:json.dump(report,f,sort_keys=True);f.write('\n')
 print(json.dumps(report,sort_keys=True))
except Exception:
 print(json.dumps({'status':'HOLD_INDEPENDENT_DAILY_CHECK','checks':n,'market_requests':0}));sys.exit(1)

