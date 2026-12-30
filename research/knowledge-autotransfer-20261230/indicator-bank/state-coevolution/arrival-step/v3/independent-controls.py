from collections import Counter
from decimal import Decimal
import copy,math
c=Counter()
def ck(ok,k):assert ok,k;c[k]+=1
prior=captured[0]
p0=[p for p in prior['proposals']['adaptive'] if p['accepted'] and p['origin']<63][:3]
ck([p['id'] for p in p0]==a['generated_v4_source_ids'],'exact_materialized_v4')
expr=[p['ast'] for p in p0];DAY=86400000;base=DAY*20000
binding={'source_id':'artificial-daily-01','venue':'SYNTHETIC','instrument':'SYNTHETIC.DAILY','product':'SPOT','timeframe_seconds':86400,'base_unit':'base_qty','boot_id':'ARTIFICIAL_BOOT_1','clock_state':'ARTIFICIAL_SAME_BOOT','source_lock_sha256':'a'*64}
rr=r3.fixture(3031,74);rows=[]
for i,r in enumerate(rr):
 end=base+(i+1)*DAY;rx=end+7+(i%5)*11;mono=(i+1)*DAY*1000000+8000+(i%4)*1000
 rows.append({'index':i,'open_ms':end-DAY,'end_exclusive_ms':end,'received_wall_ms':rx,'commit_wall_ms':rx+3+(i%3),'received_mono_ns':mono,'commit_mono_ns':mono+300+(i%3),'closed':True,'ohlc':[str(r[k]) for k in ('open','high','low','close')],'base_qty':str(r['base_qty'])})
def rec(n):return {'schema':intake.SCHEMA,'binding':copy.deepcopy(binding),'rows':copy.deepcopy(rows[:n])}
z=rec(64);session=intake.build_from_receipt(j['r3'],j['core'],j['sources'],j['desc'],z,intake.dig(z),binding);route=arrival.Route(r3,strategy,session)
env,pins=r3.load(j['sources']);entries=r3.catalog(pins,r3.source_descriptors(j['desc']));bank=r3.bank(rr,env,entries)
ids=[arrival.dig({'scope':route.scope,'typed_grammar_identity':p['id'],'expr':p['ast']}) for p in p0];signals={k:r3.eval_series(p['ast'],bank,entries,env) for k,p in zip(ids,p0)}
prev={k:False for k in ids};rp=False;wealth=1.;locks={}
def actual(i,t,old):
 m=float(Decimal(rows[i+2]['ohlc'][3])/Decimal(rows[i+1]['ohlc'][3])-1);turn=2*abs(int(t)-int(old));return (1-strategy.COST*turn)*(1+int(t)*m)-1,turn
def ex(n):
 z=rec(n);route.extend(intake,j['r3'],j['core'],j['sources'],j['desc'],z,intake.dig(z),binding)
def settle(i,wall,mono):
 global rp,wealth
 l=locks[i];res=route.settle(l,wall,mono)
 ck(l['id']==res['lock_id'] and res['reference_start']==i+1 and res['reference_end']==i+2,'cross_reference')
 ck(res['mature_wall_ms']==wall and res['mature_mono_ns']==mono and res['source_outcome_commit_wall_ms']<wall and res['source_outcome_commit_mono_ns']<mono,'economic_availability')
 for x in res['candidate_results']:
  k=x['candidate_id'];target=signals[k][i];nn,tu=actual(i,target,prev[k])
  ck(math.isclose(x['net'],nn,abs_tol=1e-12) and math.isclose(x['turn'],tu,abs_tol=1e-12),'candidate_full_L1');prev[k]=target
 nn,tu=actual(i,l['target'],rp)
 ck(math.isclose(res['net'],nn,abs_tol=1e-12) and math.isclose(res['turn'],tu,abs_tol=1e-12),'route_full_L1')
 wealth*=1+nn;rp=l['target']
for i in range(63,71):
 if i>63:ex(i+1)
 w=rows[i];wall=w['commit_wall_ms']+3;mono=w['commit_mono_ns']+30
 if i>=65:settle(i-2,wall-1,mono-1)
 l=route.lock(i,expr,wall,mono,wall+1,mono+1);locks[i]=l
 ck(set(l['plans'])==set(ids) and all(l['plans'][k]['signal']==signals[k][i] for k in ids),'typed_scoped_signal')
 ck(l['commit_wall_ms']<rows[i+1]['received_wall_ms'] and l['commit_mono_ns']<rows[i+1]['received_mono_ns'] and route.session.n==i+1,'actual_lock_before_future')
 ck(all(e['available_mono_ns']<l['decision_mono_ns'] and e['available_wall_ms']<l['decision_wall_ms'] for e in route.history),'maturity_before_decision')
for i in (71,72):
 ex(i+1);w=rows[i];settle(i-2,w['commit_wall_ms']+3,w['commit_mono_ns']+30)
ck(math.isclose(wealth,route.wealth,abs_tol=1e-12) and route.wealth==a['wealth_before_exit'],'wealth')
ck(not route.pending and len(route.history)==24,'feedback_counts')
print('COLD_STEP',sum(c.values()),dict(c),flush=True)
print('COLD_SCOPE',dict((k,sum(bool(signals[k][i]) for i in range(63,71))) for k in ids),'selected_risk_intervals',sum(bool(l['target']) for l in locks.values()),flush=True)
