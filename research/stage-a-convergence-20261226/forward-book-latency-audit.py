"""Forward displayed-depth diagnostic, not real fill or price prediction."""
import datetime as dt,json,hashlib,statistics,collections,math
from decimal import Decimal as D
from fractions import Fraction as F
from pathlib import Path
P=Path(__file__).resolve().parent;R=P/'forward-book-latency-private'
spec={'PF_XBTUSD':(F('1'),F('.0001')),'PF_ETHUSD':(F('.1'),F('.001'))}
sizes=(1000,10000,100000,1000000)
buckets={1000:'1k',10000:'10k',100000:'100k',1000000:'1m'}
def h(b):return hashlib.sha256(b).hexdigest()
def levels(raw,a):
 j=json.loads(raw,parse_float=D);assert j['result']=='success'
 tick,lot=spec[a]
 b=sorted([tuple(map(F,x)) for x in j['orderBook']['bids']],reverse=True)
 s=sorted([tuple(map(F,x)) for x in j['orderBook']['asks']])
 assert min(len(b),len(s))>=20 and b[0][0]<s[0][0]
 assert all(p>0 and q>0 and p%tick==0 and q%lot==0 for p,q in b+s)
 assert len({p for p,q in b})==len(b) and len({p for p,q in s})==len(s)
 return {'bid':b,'ask':s,'mid':(b[0][0]+s[0][0])/2}
def walk(xs,q):
 rem=q;value=F(0)
 for p,n in xs:
  u=min(rem,n);value+=u*p;rem-=u
  if not rem:break
 filled=q-rem
 # Independent capped cumulative volume finite difference over all levels.
 # Stop at q because further cumulative increments are exactly zero.
 cumul=F(0);v=F(0)
 for p,n in xs:
  prior=min(cumul,q);cumul+=n;v+=(min(cumul,q)-prior)*p
  if cumul>=q:break
 assert filled==min(cumul,q) and v==value
 return filled/q,(value/q if filled==q else None)
def strf(v):return str(v) if v is not None else None
def main():
 m=json.loads((R/'manifest.json').read_bytes());assert len(m)==8 and len({(x['asset'],x['round']) for x in m})==8
 rows={};src={}
 for x in m:
  a=x['asset'];i=x['round'];b=(R/x['file']).read_bytes();assert h(b)==x['sha256'] and 0<=x['age_ms']<=5000
  src[a,i]=dt.datetime.fromisoformat(x['server_utc']);rows[a,i]=levels(b,a)
 c=(P/'analytics-calibration-fixed.json').read_bytes();assert h(c)=='9e1cab3b2a128573f9cfcf40e6888cbf148051b24e8e7681d44a3d72a84c33f2'
 envelope={(x['asset'],x['side'],x['usd_size']):F(x['p95_cost_envelope_bps']) for x in json.loads(c)['calibration_arms']}
 private=[];count=collections.Counter();stats=collections.defaultdict(list);worst=F(0);pair_times=[]
 for a in spec:
  for i in range(3):
   dt_s=(src[a,i+1]-src[a,i]).total_seconds()
   if not 60<=dt_s<=100:
    count['pair_time_rejected']+=1;continue
   pair_times.append(dt_s);one,two=rows[a,i],rows[a,i+1];m0,m1=one['mid'],two['mid']
   for side in ('bid','ask'):
    sign=1 if side=='ask' else -1
    for n in sizes:
     lot=spec[a][1];q=(F(n)/m0//lot)*lot
     assert q>0 and q*m0<=n and (q+lot)*m0>n
     fa,va=walk(one[side],q);fb,vb=walk(two[side],q)
     ta,tva=walk(one[side][:20],q);tb,tvb=walk(two[side][:20],q)
     assert ta<=fa and tb<=fb
     count['oracle_walk_checks']+=4;count['cases']+=1;count['full_prior_complete']+=fa==1;count['full_later_complete']+=fb==1
     count['top20_prior_partial_or_empty']+=ta<1;count['top20_later_partial_or_empty']+=tb<1
     count['top20_completion_state_changed']+=(ta==1)!=(tb==1)
     case={'asset':a,'pair':i,'side':side,'nominal_usd':n,'quantity_exact':str(q),'earlier_full_coverage':str(fa),'later_full_coverage':str(fb),'earlier_top20_coverage':str(ta),'later_top20_coverage':str(tb),'timing_seconds':dt_s}
     if va is None or vb is None:
      case['status']='UNKNOWN_INSUFFICIENT_DISPLAYED_DEPTH';count['full_comparison_unknown']+=1
     else:
      early=sign*(va/m0-1)*10000;late_own=sign*(vb/m1-1)*10000
      drift=sign*(m1/m0-1)*10000;depth=sign*(vb-m1)/m0*10000;arrival=sign*(vb/m0-1)*10000
      assert arrival==drift+depth and depth==late_own*m1/m0
      delta=arrival-early
      cap=envelope[(a,side,buckets[n])]
      count['paired_full_comparisons']+=1;count['exact_decompositions']+=2
      count['own_earlier_exceeds']+=early>cap;count['own_later_exceeds']+=late_own>cap;count['arrival_exceeds']+=arrival>cap
      count['arrival_exceeds_while_own_later_inside']+=arrival>cap and late_own<=cap
      stats[a,n].append((abs(delta),abs(drift),max(F(0),arrival),arrival>cap,late_own>cap))
      worst=max(worst,abs(delta))
      case.update({'status':'COMPLETE_SCOPED_DISPLAYED_DEPTH','earlier_cost_bps':str(early),'later_own_cost_bps':str(late_own),'signed_mid_drift_bps':str(drift),'later_depth_relative_earlier_mid_bps':str(depth),'total_arrival_relative_earlier_mid_bps':str(arrival),'delta_vs_prior_book_bps':str(delta)})
     private.append(case)
 # Partial and exact fill, no fabricated VWAP.
 assert walk([(F(2),F(3)),(F(3),F(4))],F(8))==(F(7,8),None)
 assert walk([(F(2),F(3)),(F(3),F(4))],F(4))==(F(1),F(9,4))
 assert walk([(F(2),F(3)),(F(3),F(4))],F(3))==(F(1),F(2))
 private_payload={'scope':'future snapshot displayed-depth diagnostic, not exchange fills','rows':private,'source_manifest_sha256':h((R/'manifest.json').read_bytes())}
 private_bytes=(json.dumps(private_payload,sort_keys=True,indent=2)+'\n').encode()
 p=P/'forward-book-latency-results-private.json'
 if p.exists():assert p.read_bytes()==private_bytes
 else:
  with p.open('xb') as f:f.write(private_bytes)
 groups=[]
 for (a,n),v in sorted(stats.items()):
  groups.append({'asset':a,'nominal':n,'scoped_cases':len(v),'median_abs_arrival_cost_change_bps':float(statistics.median(x[0] for x in v)),'max_abs_arrival_cost_change_bps':float(max(x[0] for x in v)),'max_abs_mid_drift_bps':float(max(x[1] for x in v)),'later_own_envelope_exceeded':sum(x[4] for x in v),'arrival_envelope_exceeded':sum(x[3] for x in v)})
 out={'status':'L1_PROSPECTIVE_DISPLAYED_DEPTH_DIAGNOSTIC','planned_pairs':6,'actual_pairs':len(pair_times),'actual_source_snapshots':8,'min_pair_seconds':min(pair_times) if pair_times else None,'max_pair_seconds':max(pair_times) if pair_times else None,'counts':dict(count),'max_abs_arrival_cost_change_bps':float(worst),'groups':groups,'private_result_sha256':h(private_bytes),'scope':'Adjacent same-market snapshots separated by at least one minute; order quantity fixed at prior mid, no actual venue fill, no independent latency distribution or market impact. Prior calibration not re-fit; pair cases correlated. Complete displayed depth only for VWAP, UNKNOWN on partial.', 'actual_native_orders':0,'real_orders':0,'qualified_strategies':0,'formal_stage_A':'HOLD','raw_rows_public':0}
 print(json.dumps(out,sort_keys=True,indent=2))
if __name__=='__main__':main()
