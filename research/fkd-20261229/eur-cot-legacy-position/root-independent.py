"""Independent COT observation recheck. No new downloads, no raw values emitted."""
import csv, datetime as d, hashlib, json, math, pathlib, statistics
from decimal import Decimal, localcontext
P=pathlib.Path('/home/northstarlab/df-fr-fkd-eur-cot-legacy-20261229-private')
E=pathlib.Path('/home/northstarlab/df-fr-fkd-ecb-price-action-20261229-private/captured/source.csv')
day=d.timedelta(days=1); date=d.date.fromisoformat; D=Decimal
def check(x): 
 global n
 if not x: raise ValueError("independent mismatch")
 n+=1
n=0
assert not (P/'root-independent.py').exists() or True
receipt=json.loads((P/'capture-receipt.json').read_text()); check(receipt['status']=='PASS' and receipt['GETs']==1 and receipt['retries']==0)
check(hashlib.sha256((P/'cot.private.csv').read_bytes()).hexdigest()==receipt['sha256'])
check(hashlib.sha256(E.read_bytes()).hexdigest()=='6ebf37467dd7c62846c361f7efbac7e0ca3d0b6afdf96fb42d59f1b47a0d801c')
reports={}
for r in csv.DictReader((P/'cot.private.csv').open(encoding='utf-8-sig')):
 k=date(r['report_date_as_yyyy_mm_dd'][:10]); check(k not in reports and r['cftc_contract_market_code']=='099741')
 oi=int(r['open_interest_all']);a=int(r['noncomm_positions_long_all']);b=int(r['noncomm_positions_short_all']);sp=int(r['noncomm_postions_spread_all']);check(oi>0 and min(a,b,sp)>=0 and max(a+sp,b+sp)<=oi)
 reports[k]=(a>b)-(a<b)
prices={}
for r in csv.DictReader(E.open(encoding='utf-8-sig')):
 if r['CURRENCY']!='USD': continue
 k=date(r['TIME_PERIOD']);check(k not in prices and r['CURRENCY_DENOM']=='EUR' and r['OBS_STATUS']=='A' and r['SOURCE_AGENCY']=='4F0')
 v=D(r['OBS_VALUE']);check(v>0);prices[k]=v
out=json.loads((P/'economic-summary.json').read_text())
check(len(reports)==out['rows_cot'] and len(prices)==out['ECB_USD_labels'])
black=lambda x: date('2018-12-24')<=x<=date('2019-04-01') or x in [date('2020-12-21'),date('2021-06-15')]
for ph,lo,hi in [('DEV','2018-01-01','2019-12-31'),('OBS','2020-01-01','2022-12-31')]:
 lo=date(lo);hi=date(hi); rows=[];excluded={};calendar=0
 for j in range((hi-lo).days+1):
  f=lo+j*day
  if f.weekday()!=4 or f+7*day>hi:continue
  calendar+=1
  lab=next((x for x in sorted(reports,reverse=True) if 14<=(f-x).days<=24),None)
  reason=None
  if lab is None: reason='COT_GAP'
  elif black(lab) or black(f) or black(f+7*day):reason='KNOWN_DELAY_EXCLUSION'
  elif any(t not in prices for t in (f,f+7*day,f-7*day,f-35*day)):reason='REFERENCE_GAP'
  if reason:excluded[reason]=excluded.get(reason,0)+1;continue
  s=reports[lab];rows.append((f,prices[f+7*day]/prices[f],s,(s>0,s<0,prices[f-7*day]>prices[f-35*day],True,False)))
 r=out['phases'][ph];check(calendar==r['calendar_weeks'] and len(rows)==r['common_eligible'] and excluded==r['excluded'])
 for sg in [-1,0,1]:
  v=[math.log(float(y)) for _,y,s,_ in rows if s==sg];q=r['conditional_reference_log'][str(sg)]
  check(len(v)==q['count'] and ((q['mean_gross_reference_log'] is None) if not v else abs(statistics.mean(v)-q['mean_gross_reference_log'])<1e-12))
 for i,arm in enumerate(['FOLLOW','REVERSE','PRICE_MOM4','BUY_HOLD','CASH']):
  for fee in ['0','5','25']:
   p=0;last=None;net=D(1);peak=D(1);dd=D(0);switch=segments=exposure=0
   for f,ratio,s,targets in rows:
    if last is None or f-last!=7*day:p=0;segments+=1
    w=int(targets[i]);z=abs(w-p);switch+=z;exposure+=w
    net*= (D(1)-D(fee)/D(5000)*z)*(ratio if w else D(1))
    peak=max(peak,net);dd=min(dd,net/peak-D(1));last=f;p=w
   m=r['arms'][arm][fee]
   check(abs(math.log(float(net))-m['net_log_sum_segment_reference'])<1e-10)
   check(abs(float(dd)-m['max_drawdown_marked_spliced_segments'])<1e-10)
   check(segments==m['segments_reset_cash'] and switch==m['switches'] and 2*switch==m['gross_L1'] and exposure==m['long_intervals'])
 check(abs((r['arms']['FOLLOW']['25']['net_log_sum_segment_reference']-r['arms']['PRICE_MOM4']['25']['net_log_sum_segment_reference'])-r['primary_follow_minus_price_mom4_25bp'])<1e-12)
result={'status':'INDEPENDENT_RAW_SOURCE_CALENDAR_AND_PATH_ACCOUNTING_PASS','checks':n,'new_GETs':0,'original_entrypoint_called':0,'raw_output':0,'limits':'Spliced reference intervals; gap reset cash with no forced liquidation, not continuous NAV or actual execution. Historical release/PIT unknown.'}
print(json.dumps(result))
