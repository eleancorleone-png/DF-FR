"""Fixed trade-path funding timestamp sensitivity, never a fill or strategy qualification."""
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D, localcontext
import collections,itertools,datetime as dt,hashlib,json,math,sqlite3,statistics,sys

P=Path(__file__).resolve().parent
R=P/'kraken-annual-private'
H=3600000
S=int(dt.datetime(2026,9,10,tzinfo=dt.timezone.utc).timestamp()*1000)
TIMES=tuple(range(S,S+336*H,H))
PINS={'integrated-cost-ledger-private.sqlite':'5a335a2dfa117b5f8ff04b0099d99ebfeb0c7219506bc8f0f903d16c06cb0065',
'integrated-cost-funding-summary.json':'7fd6e81cd89db9fe87e4158b4370908766851341f7bb82c981268af29d40de74',
'kraken-annual-private/manifest.json':'4e411e05fda05dc846789034e0b29fa492484d3dae1c81893b0d36818afa4e65'}
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,h):b=p.read_bytes();assert sha(b)==h;return b
def read_sources():
 m=json.loads(pin(R/'manifest.json',PINS['kraken-annual-private/manifest.json']));result={}
 for a in ('PF_XBTUSD','PF_ETHUSD'):
  marks={}
  for e in m:
   if e['symbol']==a and e['kind']=='mark':
    for x in json.loads(pin(R/e['file'],e['sha256']),parse_float=D)['candles']:
     if x['time'] in TIMES:
      assert x['time'] not in marks;marks[x['time']]=F(x['close'])
  if a=='PF_XBTUSD':
   b=pin(P/'kraken-pf-xbt-funding-private.json','7414ce444770df74ee84a6084f129142fa0853ece4a4ac5774da3a2ff9600495')
  else:
   e=next(x for x in m if x['symbol']==a and x['kind']=='funding');b=pin(R/e['file'],e['sha256'])
  rates={}
  for x in json.loads(b,parse_float=D)['rates']:
   t=int(dt.datetime.fromisoformat(x['timestamp'].replace('Z','+00:00')).timestamp()*1000)
   if S<=t<=TIMES[-1]+H:
    assert t not in rates;rates[t]=F(x['fundingRate'])
  assert set(marks)==set(TIMES) and set(rates)==set(TIMES)|{TIMES[-1]+H}
  result[a]=(marks,rates)
 return result

def prepare(records,times,marks,rates):
 expected=set(times);ev={}
 for t,k,b in records:
  if t not in expected or k not in ('FUNDING','PRICE_PROXY') or (t,k) in ev:raise ValueError('event_scope_or_duplicate')
  ev[t,k]=json.loads(b)
 if not all(t in marks and marks[t]>0 and t in rates and t+H in rates and (t,'FUNDING') in ev for t in times):raise ValueError('missing_or_invalid_source')
 q=F(0); rows=[]
 for t in times:
  f=ev[t,'FUNDING'];trade=ev.get((t,'PRICE_PROXY'))
  d=F(trade['qty']) if trade else F(0); px=F(trade['proxy_price']) if trade else None;fee=F(trade['taker_fee_scenario']) if trade else F(0)
  before=q;q+=d
  if q<0 or (trade and (d==0 or px<=0 or fee<0 or (before and q!=0) or (not before and q<=0))):raise ValueError('position_or_trade_invalid')
  if F(f['qty'])!=q or F(f['official_absolute_rate'])!=rates[t] or F(f['actual_virtual_cash'])!=-q*rates[t]:raise ValueError('recorded_funding_mismatch')
  rows.append((t,before,q,d,px,fee,marks[t],rates[t],rates[t+H]))
 if q:raise ValueError('non_flat_terminal')
 return rows

def metric(nav,cycle):
 if len(nav)<2 or any(x<=0 for x in nav):raise ValueError('nonpositive_or_missing_equity')
 peak=nav[0];dd=F(0)
 for v in nav:
  peak=max(peak,v);dd=max(dd,1-v/peak)
 r=[b/a-1 for a,b in zip(nav,nav[1:])]
 with localcontext() as ctx:
  ctx.prec=50
  rr=[D(v.numerator)/D(v.denominator) for v in r]
  dm=sum(rr,D(0))/D(len(rr)); dv=sum((v-dm)**2 for v in rr)/D(len(rr)-1) if len(rr)>1 else None
  mean=statistics.fmean(float(v) for v in rr);sd=statistics.stdev(float(v) for v in rr) if len(rr)>1 else None
  assert math.isclose(mean,float(dm),rel_tol=1e-12,abs_tol=1e-15)
  if dv is not None:assert math.isclose(sd,float(dv.sqrt()),rel_tol=1e-12,abs_tol=1e-15)
 return {'return':nav[-1]/nav[0]-1,'drawdown':dd,'hourly_mean':mean,'hourly_sd':sd,
         'mean_over_sd':float(mean)/sd if sd else None,'closed_cycles':len(cycle),
         'win_rate':F(sum(x>0 for x in cycle),len(cycle)) if cycle else None}

def run(cap,rows,variant):
 cash=cap; wallet=cap; entry=None; nav=[cap]; funding=F(0);checks=0;cycles=[];cycle=F(0)
 for t,before,q,d,px,fee,mark,r,next_r in rows:
  if d:
   cash-=d*px+fee;wallet-=fee
   if d>0:
    assert entry is None;entry=px;cycle=-fee
   else:
    assert entry is not None;realized=before*(px-entry);wallet+=realized;cycle+=realized-fee;cycles.append(cycle);entry=None;cycle=F(0)
  fund=-q*(r if variant=='row_t' else next_r)
  funding+=fund;cash+=fund;wallet+=fund
  if q:cycle+=fund
  n=cash+q*mark
  oracle=wallet+(q*(mark-entry) if q else F(0))
  assert n==oracle and n>0 and q*mark<=n; checks+=3;nav.append(n)
 assert entry is None and sum(cycles,F(0))==nav[-1]-cap
 return metric(nav,cycles),funding,checks

def neg_controls():
 r=F(2);t=(0,H);marks={0:F(100),H:F(100)};rates={0:r,H:r,2*H:r}
 def f(q,rt):return json.dumps({'qty':str(q),'official_absolute_rate':str(rt),'actual_virtual_cash':str(-q*rt)})
 def o(q):return json.dumps({'qty':str(q),'proxy_price':'100','taker_fee_scenario':'0'})
 records=[(0,'PRICE_PROXY',o(1)),(0,'FUNDING',f(1,r)),(H,'PRICE_PROXY',o(-1)),(H,'FUNDING',f(0,r))]
 good=prepare(records,t,marks,rates);assert run(F(200),good,'row_t')[1]==-r
 bad=[(records[:-1],marks,rates),(records+[records[0]],marks,rates),(records,{0:F(100)},rates),(records,marks,{0:r,H:r}),(records,marks,{0:F(3),H:r,2*H:r}),(records,{0:F(0),H:F(100)},rates), ([(0,'FUNDING',f(0,r)),(H,'FUNDING',f(1,r))],marks,rates)]
 rejects=0
 for b,m,v in bad:
  try:prepare(b,t,m,v)
  except ValueError:rejects+=1
  else:raise AssertionError('negative accepted')
 for nav in ([F(10),F(0)],[F(0),F(1)],[F(10)]):
  try:metric(nav,[])
  except ValueError:rejects+=1
  else:raise AssertionError('bad equity accepted')
 z=metric([F(10),F(10),F(10)],[]);assert z['win_rate'] is None and z['mean_over_sd'] is None and z['drawdown']==0
 return {'negative_rejects':rejects,'cash_zero_denominator_and_no_closed_trades':True}

def main():
 for p,h in PINS.items():pin(P/p,h)
 prior=json.loads((P/'integrated-cost-funding-summary.json').read_bytes());data=read_sources()
 db=sqlite3.connect(f'file:{P/"integrated-cost-ledger-private.sqlite"}?mode=ro',uri=True)
 assert db.execute('select count(*) from e').fetchone()[0]==22752
 result=[];checks=0;pair_telescope=0;nonzero=0
 for x in prior['results']:
  a=x['asset'];cap=F(x['capital']);case=f"{a}-{x['capital']}-{x['mode']}-{x['policy']}"
  rows=prepare(db.execute('select t,k,body from e where c=? order by t,k',(case,)).fetchall(),TIMES,*data[a])
  ma,fa,n1=run(cap,rows,'row_t');mb,fb,n2=run(cap,rows,'row_t_plus_1h');checks+=n1+n2
  telescoped=sum((d*r for t,b,q,d,p,fee,mark,r,nr in rows),F(0))
  assert fb-fa==telescoped;pair_telescope+=1
  assert ma['return']+((fb-fa)/cap)==mb['return']
  for k,orig in [('return','net_return_proxy'),('drawdown','sampled_mark_drawdown')]:
   assert math.isclose(float(ma[k]),x[orig],rel_tol=1e-12,abs_tol=1e-12);checks+=1
  assert math.isclose(float(fa/cap),x['funding_over_cap'],rel_tol=1e-12,abs_tol=1e-12);checks+=1
  nonzero+=fa!=fb
  result.append((a,x['capital'],x['mode'],x['policy'],ma,mb,fa,fb))
 db.close()
 sign=lambda x:(x>0)-(x<0);groups=collections.defaultdict(list)
 for a,c,m,p,x,y,fa,fb in result:groups[a,c,m].append((p,x,y))
 pair_changed=0;group_changed=0;pair_count=0
 for vs in groups.values():
  changed=False
  for (_,x,y),(_,u,v) in itertools.combinations(vs,2):
   pair_count+=1;z=sign(x['return']-u['return'])!=sign(y['return']-v['return']);pair_changed+=z;changed|=z
  group_changed+=changed
 cash=[(x,y) for a,c,m,p,x,y,fa,fb in result if p=='cash']
 assert all(x['win_rate'] is y['win_rate'] is None and x['mean_over_sd'] is y['mean_over_sd'] is None for x,y in cash)
 vals=[abs(y['return']-x['return'])*10000 for a,c,m,p,x,y,fa,fb in result]
 dd=[abs(y['drawdown']-x['drawdown'])*10000 for a,c,m,p,x,y,fa,fb in result]
 rpt={'status':'L1_FIXED_PATH_FUNDING_TIMESTAMP_SENSITIVITY','prior_cases':len(result),'variants':2,'hourly_nav_oracle_checks':checks,'exact_boundary_identity_cases':pair_telescope,'funding_changed_cases':nonzero,'max_abs_return_delta_bps':float(max(vals)),'median_abs_return_delta_bps':float(statistics.median(vals)),'max_abs_sampled_drawdown_delta_bps':float(max(dd)),'return_sign_changed_cases':sum(sign(x['return'])!=sign(y['return']) for a,c,m,p,x,y,fa,fb in result),'paired_within_group_order_relations':pair_count,'pair_relation_changes':pair_changed,'groups_with_changes':group_changed,'groups':len(groups),'closed_cycle_counts':sum(x['closed_cycles'] for a,c,m,p,x,y,fa,fb in result),'win_rate_changed_cases':sum(x['win_rate']!=y['win_rate'] for a,c,m,p,x,y,fa,fb in result),'cash_undefined_ratio_winrate_cases':len(cash),'negative_controls':neg_controls(),'formal_acceptance':'HOLD','raw_rows_public':0,'real_orders':0,'qualified_strategies':0,'scope':'Both historical timestamp hypotheses; unchanged committed proxy trades, not true fill timeline or adaptive sizing. Exact current exchange rate label semantics remain unverified; no L2/L3 or new OOS.'}
 if len(sys.argv)==2:
  def metric_record(a):
   out={}
   for k,v in a.items():
    out[k]={'status':'NOT_APPLICABLE','value':None,'reason':'no closed cycle' if k=='win_rate' else 'zero variation'} if v is None else {'status':'OBSERVED_SCOPED','value':str(v) if isinstance(v,F) else v}
   return out
  payload={'schema':'DF_FR_SCOPED_MACHINE_STATISTICS','source_result':'ab66299e4f7e756b2336c9213f6c932ca16e383d','qualification':'HOLD','real_execution':'NOT_AUTHORIZED','rows':[]}
  for a,c,m,p,x,y,fa,fb in result:
   for alignment,met,fund in [('row_t',x,fa),('row_t_plus_1h',y,fb)]:
    payload['rows'].append({'case_id':f'{a}-{c}-{m}-{p}','asset':a,'capital_usd':c,'size_mode':m,'policy':p,'alignment_hypothesis':alignment,'completed_hours':336,'scope':'L1_SCOPED_FIXED_PROXY_PATH','observed_fill_truth':{'status':'UNKNOWN','value':None},'historical_rule_truth':{'status':'UNKNOWN','value':None},'funding_pnl_usd_exact':str(fund),'metrics':metric_record(met)})
  dst=Path(sys.argv[1]); b=(json.dumps(payload,sort_keys=True,indent=2)+'\n').encode()
  if dst.exists():
   assert dst.read_bytes()==b
  else:
   with dst.open('xb') as f:f.write(b)
 print(json.dumps(rpt,sort_keys=True,indent=2))
if __name__=='__main__':main()
