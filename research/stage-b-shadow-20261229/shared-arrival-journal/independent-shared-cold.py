import json,sqlite3,hashlib,stat,sys
from pathlib import Path
from decimal import Decimal
from fractions import Fraction as F
R=Path(__file__).resolve().parent; T=R/'synthetic-controls-private'
S=R.parent/'df-fr-wide-shadow-seeds-20261229-private'/'candidate-seeds.json'
N=0
def ck(x):
 global N; N+=1
 if not x:raise AssertionError
def rd(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def conn(p):return sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)
try:
 ck(stat.S_IMODE(R.stat().st_mode)==stat.S_IMODE(T.stat().st_mode)==0o700)
 for n,h in [('journal.py','0480500ca1190c976b0e72642b1afaf8bca41170059ba1e9d91793211d2465bc'),('journal-controls.py','7c7051aa88f94c7f4dff5dd2b83947524a1f2cb342fe04dd5e145e3d60b2294e'),('consumer.py','f4b441b658d116a23c2bb4ad528b8dfb2e3dfd85d45e24b157d4de027cebc913')]:ck(sha(R/n)==h)
 report=rd(R/'journal-controls-technical.json');ck(report['checks']==78 and report['actual_crash_boundaries']==3 and report['actual_consumer_arithmetic_checks']==720 and report['status']=='PASS_SYNTHETIC_SHARED_JOURNAL_RECOVERY_ONLY')
 profile=rd(R/'consumer-bounded-profile.json');ck(profile['completed_events']==132 and profile['bound_stop']=='PILOT_NUMERIC_CAPACITY' and profile['max_wealth_bits']<=4096 and profile['actual_market'] is False)
 names=['dedup','restart','gap','capacity','witness_order','crash_before','crash_after_commit','crash_before_witness_commit','consumer_fail','actual_consumer']
 ck({p.stem for p in T.glob('*.sqlite')}==set(names))
 before={n:sha(T/(n+'.sqlite')) for n in names}
 allrows={}
 for n in names:
  p=T/(n+'.sqlite');ck(stat.S_IMODE(p.stat().st_mode)==0o600 and not p.is_symlink())
  with conn(p) as d:
   ck(d.execute('pragma application_id').fetchone()[0]==0x4446524a and d.execute('pragma user_version').fetchone()[0]==1)
   ck(d.execute('pragma integrity_check').fetchone()[0]=='ok' and not d.execute('pragma foreign_key_check').fetchall())
   scope,source,cap=d.execute('select scope,source,capacity from meta').fetchone();ck(scope=='SYNTHETIC_CONTROL' and source=='wss://data-stream.binance.vision:443/ws/solusdt@kline_1m')
   sessions=d.execute('select * from sessions order by generation').fetchall()
   segments=d.execute('select * from segments order by segment').fetchall()
   obs=d.execute('select * from observations order by seq').fetchall()
   quality=dict(d.execute('select * from quality'));ck(all(isinstance(v,int) and v>=0 for v in quality.values()))
   ck(len(obs)<=cap and len({x[1] for x in obs})==len(obs))
   ck(all(y[1]>x[1] and y[2]>x[2] for x,y in zip(obs,obs[1:])))
   for s in segments:
    rows=[x for x in obs if x[4]==s[0]];ck(len(rows)==s[3] and [x[5] for x in rows]==list(range(1,len(rows)+1)))
    ck(s[1] in {x[0] for x in sessions} and s[4] is not None)
    for a,b in zip(rows,rows[1:]):ck(b[1]==a[1]+60000 and a[10] is not None and a[10]<b[6])
   ck(all(x[10] is None or x[10]>x[6] for x in obs))
   ck(not any(x[1]=='ACTIVE' for x in sessions))
   allrows[n]=(sessions,segments,obs,quality)
 q=allrows['dedup'];ck(len(q[2])==2 and q[3]['conflict']==q[3]['duplicate']==1 and q[1][-1][2]=='HOLD')
 q=allrows['restart'];ck(len(q[0])==2 and [x[3] for x in q[1]]==[2,1] and q[3]['duplicate']==1)
 q=allrows['gap'];ck([x[2] for x in q[1]]==['GAP','HOLD'] and [x[3] for x in q[1]]==[1,1] and q[3]['gap']==q[3]['out_of_order']==1)
 q=allrows['capacity'];ck(len(q[2])==1 and q[3]['capacity']==1 and q[1][0][2]=='HOLD')
 q=allrows['witness_order'];ck(len(q[2])==1 and q[3]['witness_missing']==1)
 q=allrows['crash_before'];ck(len(q[0])==2 and len(q[2])==1 and q[2][0][3]==2 and q[0][0][1]=='INTERRUPTED')
 for n in ['crash_after_commit','crash_before_witness_commit']:
  q=allrows[n];ck(len(q[0])==len(q[1])==len(q[2])==2 and q[0][0][1]=='INTERRUPTED' and q[1][0][2]=='INTERRUPTED' and q[2][0][10] is None and q[2][1][10] is not None and q[3]['duplicate']==1)
 q=allrows['consumer_fail'];ck(len(q[2])==1 and q[3]['consumer_hold']==1 and q[1][0][2]=='HOLD')
 sessions,segments,obs,quality=allrows['actual_consumer'];ck(len(sessions)==len(segments)==2 and len(obs)==13 and quality['duplicate']==1 and all(x[10] is not None for x in obs))
 seeds=rd(S)['rows'];ck(len(seeds)==12 and sha(S)=='029cc1099e93a69741486885f02f0e3258c87ff64c81d7ec5548dd793634c902')
 def ev(a,f):
  if a[0]=='term':return a[2] if a[1]=='b' else f[a[2]] if a[2] in f else F(0)
  x,y=ev(a[1],f),ev(a[2],f)
  return x>y if a[0]=='gt' else x<y if a[0]=='lt' else x and y
 labels=[];decisions=[];account={r['native_candidate_id']:{str(f):([F(0),F(1)],F(1)) for f in (F(0),F(1,400))} for r in seeds};arith=0
 for ix,x in enumerate(obs[:12],1):
  bar=json.loads(x[7]);envelope=json.loads(x[8]);r=json.loads(x[9]);ck(bar==envelope['payload']['k'] and json.loads(envelope['wire_text'])==envelope['payload'] and x[5]==r['record_index']==ix)
  labels.append((F(Decimal(bar['o'])),F(Decimal(bar['c']))))
  if ix>=6:
   c=labels[-1][1];f={'body':c-labels[-1][0],'delta1':c-labels[-2][1],'delta5':c-labels[-6][1]}
   t={s['native_candidate_id']:'1/4' if ev(s['ast'],f) else '0' for s in seeds};ck(r['decision']=={'decision_after_record':ix,'targets':t});decisions.append(t)
  else:ck(r['decision'] is None)
  if ix<8:ck(r['reference_updates']==[] and r['arithmetic_checks']==0)
  else:
   ret=labels[-1][1]/labels[-2][1]-1;targets=decisions[ix-8]
   ck(len(r['reference_updates'])==24 and r['arithmetic_checks']==144)
   for u in r['reference_updates']:
    id=u['candidate_id'];fee=F(u['fee']);tw=F(targets[id]);prior,w=account[id][str(fee)]
    gross=tw*ret;turn=abs(tw-prior[0])+abs(1-tw-prior[1]);net=(1-fee*turn)*(1+gross)-1;dr=[tw*(1+ret)/(1+gross),(1-tw)/(1+gross)];wealth=w*(1+net)
    ck(F(u['target'])==tw and F(u['net'])==net and F(u['turn'])==turn and F(u['wealth'])==wealth and [F(v) for v in u['weights']]==dr);arith+=6
    account[id][str(fee)]=(dr,wealth)
  ck(r['real_orders']==0 and r['virtual_fills'] is False and r['decision_eligible'] is False and r['formal_qualification']=='NOT_EVALUATED')
 st=json.loads(segments[0][4]);fresh=json.loads(segments[1][4]);ck(st['received']==12 and st['reference_intervals']==5 and len(st['window'])==6 and fresh['received']==1 and fresh['reference_intervals']==0 and len(fresh['window'])==1 and fresh['pending'] is None and fresh['held'] is None)
 for id,fees in account.items():
  for fee,(weights,wealth) in fees.items():
   b=st['book'][id][fee];ck([F(v) for v in b['weights']]==weights and F(b['wealth'])==wealth and b['updates']==5)
   b=fresh['book'][id][fee];ck(b['weights']==['0','1'] and b['wealth']=='1' and b['updates']==0)
 ck(all(sha(T/(n+'.sqlite'))==v for n,v in before.items()))
 out={'status':'PASS_INDEPENDENT_SYNTHETIC_SHARED_JOURNAL_ONLY','checks':N,'synthetic_databases':10,'crash_state_recovery_receipts_verified':3,'exact_economic_arithmetic_field_checks':arith,'persisted_actual_consumer_events':13,'reference_intervals':5,'candidate_structures':12,'fee_arms':2,'resource_profile_events_observed':132,'numeric_guard_bits':4096,'resource_profile_is_not_guaranteed_minimum':True,'db_unchanged':True,'real_market_requests':0,'real_orders':0,'economic_values_output':0,'raw_values_output':0,'derived_hashes_output':0,'formal_qualification':'NOT_EVALUATED','absolute_cross_clock_qualification':'HOLD'}
 with (R/'independent-shared-cold.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
except Exception:
 print(json.dumps({'status':'HOLD_INDEPENDENT_SHARED_CHECK','checks':N,'real_market_requests':0,'economic_values_output':0}));sys.exit(1)

