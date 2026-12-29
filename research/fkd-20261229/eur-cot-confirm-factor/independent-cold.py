import csv,json,hashlib,datetime as dt,decimal as dec,collections,math,os,bisect
from pathlib import Path
from decimal import Decimal as D
dec.getcontext().prec=60
R=Path('/home/northstarlab/df-fr-fkd-cot-confirm-factor-20261229-private')
O=R.parent/'df-fr-fkd-eur-cot-legacy-20261229-private'
E=R.parent/'df-fr-fkd-ecb-price-action-20261229-private'/'captured/source.csv'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=0
def eq(a,b):
 global checks
 checks+=1
 assert a==b,(a,b)
def near(a,b):
 global checks
 checks+=1
 if a is None or b is None:assert a is b,(a,b)
 else:assert math.isclose(float(a),float(b),abs_tol=1e-11,rel_tol=1e-10),(a,b)
def yes(x):eq(bool(x),True)
for name,h in [('study.py','ba931fda13a402202a47695cb222b20d04511dac2f98d17715221f0fcdc04dab'),('protocol.md','a19623a12329708e56752b5f5462adc39b8f35a485ce7bb90d8ff2e2e1822d1f'),('cot.private.csv','8096ae4dfafebe47eecbe437cc36589023a93e4a2aa3589dc1c45953420742e4'),('capture-receipt.json','098fa7237f3260207db56a85ca41ef6e1fdd754956736e6896428e80682c2876'),('economic-summary.json','02e73f67705920f1a063b5b9e27b75efe223542b7bd473ac500ab58d592fec9e')]:eq(sha(O/name),h)
eq(sha(E),'6ebf37467dd7c62846c361f7efbac7e0ca3d0b6afdf96fb42d59f1b47a0d801c')
eq(sha(R/'factor.py'),'07d063139ad0521d80e158a063ebe05e9229b91421933da846714142295d67eb')
eq(sha(R/'protocol.md'),'1ad2c2cc582321c9fea8d31ccc1b0da42c65a269721cad9d2ac7f29329393f71')
eq(sha(R/'economic-summary.json'),'55fd3f81abc27a6578182abffb23cf08965de4dc7aff5cd9fcb29d1a9df88755')
capture=json.loads((O/'capture-receipt.json').read_bytes());eq(capture['status'],'PASS');eq(capture['sha256'],sha(O/'cot.private.csv'));eq(capture['rows'],313)
start=dt.date(2017,1,1);end=dt.date(2022,12,31)
cot={};ids=set();markets=set()
with (O/'cot.private.csv').open(encoding='utf-8-sig',newline='') as stream:
 for r in csv.DictReader(stream):
  d=dt.date.fromisoformat(r['report_date_as_yyyy_mm_dd'][:10]);yes(start<=d<=end);yes(d not in cot and r['id'] not in ids);ids.add(r['id'])
  eq(r['cftc_contract_market_code'],'099741');eq(r['contract_market_name'].strip().upper(),'EURO FX');eq(r['market_and_exchange_names'].strip().upper(),'EURO FX - CHICAGO MERCANTILE EXCHANGE')
  oi,l,s,sp=(D(r[k]) for k in ['open_interest_all','noncomm_positions_long_all','noncomm_positions_short_all','noncomm_postions_spread_all'])
  yes(oi>0 and min(l,s,sp)>=0 and l+sp<=oi and s+sp<=oi);yes(all(x==x.to_integral_value() for x in (oi,l,s,sp)))
  cot[d]=(l-s)/oi;markets.add(r['cftc_market_code'].strip())
eq(len(cot),313);eq(len(markets),1)
price={}
with E.open(encoding='utf-8-sig',newline='') as stream:
 for r in csv.DictReader(stream):
  if r['CURRENCY']!='USD':continue
  eq([r[k] for k in ('FREQ','CURRENCY_DENOM','EXR_TYPE','EXR_SUFFIX','OBS_STATUS','SOURCE_AGENCY')],['D','EUR','SP00','A','A','4F0'])
  d=dt.date.fromisoformat(r['TIME_PERIOD']);p=D(r['OBS_VALUE']);yes(start<=d<=end and p.is_finite() and p>0 and d not in price)
  price[d]=p
eq(len(price),1537)
cotdays=sorted(cot);pricedays=sorted(price)
black=[(dt.date(2018,12,24),dt.date(2019,4,1)),(dt.date(2020,12,21),dt.date(2020,12,21)),(dt.date(2021,6,15),dt.date(2021,6,15))]
def shift(d,n):return d+dt.timedelta(days=n)
def crosses(a,b):return any(max(a,lo)<=min(b,hi) for lo,hi in black)
def cohort(a,b):
 dates=[shift(a,i) for i in range((b-a).days+1) if shift(a,i).weekday()==4 and shift(a,i+7)<=b]
 rejected=collections.Counter();rows=[]
 for f in dates:
  ix=bisect.bisect_right(cotdays,shift(f,-14))-1
  if ix<0 or cotdays[ix]<shift(f,-24):rejected['COT_LABEL_GAP']+=1;continue
  d=cotdays[ix]
  if crosses(d,d) or crosses(f,shift(f,7)):rejected['KNOWN_DELAY_EXCLUSION']+=1;continue
  if ix==0 or (d-cotdays[ix-1]).days not in (6,7,8):rejected['COT_PREVIOUS_GAP']+=1;continue
  d0=cotdays[ix-1]
  if crosses(d0,d):rejected['KNOWN_DELAY_EXCLUSION']+=1;continue
  pp=[pricedays[bisect.bisect_left(pricedays,x)-1] for x in (d0,d)]
  p0,p1=pp
  if (d0-p0).days not in (1,2,3,4) or (d-p1).days not in (1,2,3,4):rejected['MATCH_PRICE_GAP']+=1;continue
  if any(k not in price for k in (f,shift(f,7),shift(f,-7),shift(f,-35))):rejected['LEGACY_REFERENCE_GAP']+=1;continue
  yes(p0<d0<d<=shift(f,-14));yes(p0<p1<d);yes((f-d).days>=14)
  a,b=int(cot[d]>cot[d0]),int(price[p1]>price[p0])
  target=(a*b,a,b,int(cot[d]>0),int(price[shift(f,-7)]>price[shift(f,-35)]),1,0)
  rows.append((f,price[shift(f,7)]/price[f],target,(a,b)))
 return dates,rejected,rows
arms=('AND_CONFIRM','POS_CHANGE_ONLY','MATCH_PRICE_ONLY','LEGACY_LEVEL','LEGACY_MOM4','BUY_HOLD','CASH');fees=(0,5,25)
summary=json.loads((R/'economic-summary.json').read_bytes())
eq(summary['market_GETs'],0);eq(summary['real_orders'],0);eq(summary['formal_qualification'],'NOT_EVALUATED');eq(summary['independent_financial_evidence'],'NOT_ESTABLISHED')
computed={}
def compute(rows,i,bp):
 total=D(1);hi=D(1);dd=D(0);prior=0;last=None;segments=0;sw=0;on=0
 gross_log=D(0);fee_log=D(0)
 for f,r,t,bits in rows:
  if last is None or (f-last).days!=7:segments+=1;prior=0
  target=t[i];change=abs(target-prior);sw+=change;on+=target
  # Independent explicit dollar book: liquid exposure when position 1; full cash otherwise.
  post_fee=total*(1-D(bp)*2*change/10000)
  total=post_fee*(r if target else D(1));hi=max(hi,total);dd=min(dd,total/hi-1)
  gross_log+=r.ln()*target;fee_log+=(1-D(bp)*2*change/10000).ln()
  near(total.ln(),gross_log+fee_log)
  prior=target;last=f
 return {'net_log_sum_segment_reference':total.ln(),'max_drawdown_marked_spliced_segments':dd,'segments_reset_cash':segments,'gross_L1':2*sw,'switches':sw,'long_intervals':on}
for phase,lo,hi,expected in [('DEV',dt.date(2018,1,1),dt.date(2019,12,31),75),('OBS',dt.date(2020,1,1),dt.date(2022,12,31),126)]:
 dates,skip,rows=cohort(lo,hi);ref=summary['phases'][phase];eq(len(rows),expected);eq(len(dates),ref['calendar_weeks']);eq(len(rows),ref['common_eligible']);eq(dict(skip),ref['excluded'])
 eq(len(rows)+sum(skip.values()),len(dates))
 vals={}
 for i,arm in enumerate(arms):
  vals[arm]={}
  for fee in fees:
   m=compute(rows,i,fee);vals[arm][str(fee)]=m
   for k,v in m.items():near(v,ref['arms'][arm][str(fee)][k])
 # 2x2 interaction and ex-post equal-count expectation (not executable).
 cells=collections.defaultdict(list)
 for _,r,_,bits in rows:cells[''.join(map(str,bits))].append(r.ln())
 means={}
 for cell in ('00','01','10','11'):
  x=cells[cell];v=ref['conditional_2x2'][cell]
  eq(len(x),v['count']);near(sum(x),v['sum_gross_reference_log']);mean=sum(x)/len(x) if x else None;means[cell]=mean;near(mean,v['mean_gross_reference_log'])
 inter=means['11']-means['10']-means['01']+means['00'] if all(x is not None for x in means.values()) else None
 near(inter,ref['four_cell_mean_interaction_descriptive'])
 x=ref['exposure_null_arithmetic_only'];on=sum(t[0] for f,r,t,b in rows);g=sum(r.ln() for f,r,t,b in rows if t[0]);avg=sum(r.ln() for f,r,t,b in rows)/len(rows);null=on*avg
 for k,v in {'candidate_long_weeks':on,'candidate_gross_reference_log':g,'expected_equal_count_uniform_assignment_gross_reference_log':null,'excess_gross_vs_same_exposure_null':g-null,'all_week_mean_reference_log':avg,'active_week_mean_reference_log':g/on if on else None}.items():near(v,x[k])
 for i,baseline in enumerate(arms[1:],1):
  q=ref['candidate_ablation_vs_each'][baseline]
  dif={str(bp):vals[arms[0]][str(bp)]['net_log_sum_segment_reference']-vals[baseline][str(bp)]['net_log_sum_segment_reference'] for bp in fees}
  for bp,v in dif.items():near(v,q['net_log_diff_by_fee'][bp])
  a={f for f,r,t,b in rows if t[0]};b={f for f,r,t,x in rows if t[i]}
  for k,v in {'cost_contrib_diff_25bp_vs_0bp':dif['25']-dif['0'],'gross_L1_diff':vals[arms[0]]['25']['gross_L1']-vals[baseline]['25']['gross_L1'],'long_count_diff':len(a)-len(b),'equal_targets':len(rows)-len(a^b),'active_intersection':len(a&b),'active_union':len(a|b),'jaccard':D(len(a&b))/len(a|b) if a|b else None}.items():near(v,q[k])
 computed[phase]={'common_weeks':len(rows),'calendar_weeks':len(dates),'exclusions':dict(skip),'cell_counts':{k:len(v) for k,v in cells.items()},'and_net25':float(vals[arms[0]]['25']['net_log_sum_segment_reference']),'and_vs_pos_net25':float(vals[arms[0]]['25']['net_log_sum_segment_reference']-vals[arms[1]]['25']['net_log_sum_segment_reference']),'and_vs_price_net25':float(vals[arms[0]]['25']['net_log_sum_segment_reference']-vals[arms[2]]['25']['net_log_sum_segment_reference'])}
out={'status':'PASS_LIMITED_INDEPENDENT_COLD_HISTORICAL_FACTOR','checks':checks,'source_hashes':{'cot':sha(O/'cot.private.csv'),'ecb':sha(E)},'protocol_sha256':sha(R/'protocol.md'),'script_sha256':sha(R/'factor.py'),'result_sha256':sha(R/'economic-summary.json'),'source_rows':{'cot':len(cot),'ecb_usd':len(price)},'phases':computed,'new_gets':0,'original_program_runs':0,'limits':['historical exposed development and observation; no independent finance','COT as-of lag and ECB reference dates not actual release or executable prices','hypothetical gross L1 and gap cash reset; no funding/actual costs/continuous NAV','exposure matching is ex-post algebraic expectation only','conditional interaction descriptive, not causal']}
os.umask(0o077)
with (R/'independent-cold.json').open('x') as f:json.dump(out,f,indent=2);f.write('\n')
print(json.dumps(out))

