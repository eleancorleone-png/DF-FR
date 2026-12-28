import csv,io,zipfile,hashlib,json,math,re,sys,stat,datetime,statistics
from pathlib import Path
from collections import Counter
from decimal import Decimal as D
n=0;bad=Counter();worst=Counter()
def ck(v,k):
 global n
 n+=1
 if not v:bad[k]+=1
def need(v,k):
 ck(v,k)
 if not v:raise ValueError(k)
def sha(x):return hashlib.sha256(x).hexdigest()
def read(p):
 need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'private_file')
 return p.read_bytes()
def cmp(a,b,k):
 if a is None or b is None:ck(a==b,k);return
 worst[k]=max(worst[k],abs(float(a)-float(b)));ck(math.isclose(float(a),float(b),rel_tol=2e-10,abs_tol=2e-11),k)
def date(d):
 return datetime.date(d//10000,d//100%100,d%100)
def unzip(p,h,member,size):
 b=read(p);need(len(b)==size and sha(b)==h,'source_zip_pin')
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  ii=z.infolist();need(len(ii)==1 and not ii[0].is_dir() and ii[0].filename.lower().endswith('.csv') and ii[0].file_size<=128*1024*1024 and z.testzip() is None,'zip_contract')
  raw=z.read(ii[0]);need(len(raw)==ii[0].file_size and sha(raw)==member,'member_pin')
 return csv.reader(io.StringIO(raw.decode('utf-8-sig')))
START=19260701;END=20240328
def value(s,missing):
 x=D(s.strip());need(x.is_finite(),'finite')
 if x in (D('-99.99'),D('-999')):
  need(missing,'rf_missing');return None
 need(x>=-100,'domain')
 return float(x/100)
def run(ind,rf,root):
 ab=read(root/'actual.stdout');need(len(ab)==4172 and sha(ab)=='16c55e0d7df65346558abeea7803431f8fbba2b76ff0420d48c5d96a252e3021','actual_pin');a=json.loads(ab)
 receipt=json.loads(read(root/'actual-receipt.json'));acq=json.loads(read(root/'source-acquisition.json'))
 need(receipt['actual_runs']==1 and receipt['data_GETs']==1 and receipt['rf_GETs']==0 and receipt['exit']==2 and receipt['stderr_bytes']==0 and receipt['stdout_sha256']==sha(ab) and sha(read(root/'actual.stderr'))==receipt['stderr_sha256'],'original_hold_receipt')
 need(acq['request_count']==1 and acq['status']==200 and acq['redirects']==0 and acq['sha256']=='e445b9f4d7cfe030efefc72f63cab5dbd6a5a12e37540a30adebcf7e8aec9a12','acquisition')
 rows=unzip(rf,'2ea687afb4b1b8f75c67bcb8b414a6bc5510e42d36b8671335b0fced2ae3b985','405edd66965f6a70d4956091fc37787faad85e86597c76ecad4bfb607253a05d',179691)
 ds=[];mrf=[];header=False;previous=0
 for row in rows:
  row=[x.strip() for x in row]
  if row==['','Mkt-RF','SMB','HML','RF']:header=True;continue
  if not row or not re.fullmatch('[0-9]{8}',row[0]):continue
  d=int(row[0]);date(d);need(header and len(row)==5 and d>previous,'rf_row');previous=d
  if d>END:break
  if d<START:continue
  ex,r=value(row[1],False),value(row[4],False);need(ex+r>-1 and r>-1,'rf_domain');ds.append(d);mrf.append((ex+r,r))
 names='agric food soda beer smoke toys fun books hshld clths hlth medeq drugs chems rubbr txtls bldmt cnstr steel fabpr mach elceq autos aero ships guns gold mines coal oil util telcm persv bussv comps chips labeq paper boxes trans whlsl rtail meals banks insur rlest fin other'.split()
 rows=unzip(ind,'e445b9f4d7cfe030efefc72f63cab5dbd6a5a12e37540a30adebcf7e8aec9a12','b307c16130d544a18e6f996ff5441c2474cf94d2961fa2dc72eca9876b0e7a2c',4028652)
 marker=header=False;data=[];days=[];previous=0
 for row in rows:
  row=[v.strip() for v in row]
  if not marker:
   if len(row)==1 and re.search(r'average\s+value\s+weighted\s+returns\s*[-]+\s*daily',row[0],re.I):marker=True
   continue
  if not header:
   if len(row)==49 and [v.lower() for v in row[1:]]==names:header=True
   continue
  if len(row)!=49 or not re.fullmatch('[0-9]{8}',row[0]):
   if days:break
   continue
  d=int(row[0]);date(d);need(previous<d,'industry_date');previous=d
  if d>END:break
  if d<START:continue
  days.append(d);data.append([value(v,True) for v in row[1:]])
 need(days==ds and len(ds)==25710 and ds[0]==START and ds[-1]==END,'calendar')
 miss=sum(x is None for row in data for x in row);ck(miss==a['missing_cells'],'missing_count')
 # Independent per-column pass: construct time-series of eligible-state and raw inverse-vol long targets; no account results stored/emitted for HOLD arms.
 N=len(ds);eligible=[0]*N;active=[0]*N;entries=[0]*N;exits=[0]*N;weight_sum=[0.]*N
 hold={'trend':None,'eligible_equal':None}
 for j,col in enumerate(zip(*data)):
  idx=1.;ema1=ema2=None;hist=[];changes=[];returns=[];streak=0;prior_upper=None;trail=None
  # Holding status computed at t close is tested only against next close's input.
  for i,r in enumerate(col):
   if r is None or r==-1:
    idx=1.;ema1=ema2=None;hist=[];changes=[];returns=[];streak=0;prior_upper=None;trail=None;continue
   prev=idx;idx=idx*(1+r);streak+=1;hist.append(idx);changes.append(abs(idx-prev));returns.append(r)
   if len(hist)>40:hist.pop(0);changes.pop(0)
   if len(returns)>14:returns.pop(0)
   ema1=idx if ema1 is None else ema1+(idx-ema1)*(2/21)
   ema2=idx if ema2 is None else ema2+(idx-ema2)*(2/41)
   upper=min(max(hist[-20:]),ema1+2.8*math.fsum(changes[-20:])/20) if len(hist)>=20 else None
   lower=max(min(hist),ema2-2.8*math.fsum(changes)/40) if len(hist)==40 else None
   old_upper=prior_upper;prior_upper=upper
   if streak<41:continue
   mu=math.fsum(returns)/14;sig=math.sqrt(math.fsum((v-mu)**2 for v in returns)/13)
   if not math.isfinite(sig) or sig<=0:
    exits[i]+=trail is not None;trail=None;continue
   eligible[i]+=1
   if trail is not None:
    if idx<trail:trail=None;exits[i]+=1
    else:
     new=max(trail,lower);ck(new>=trail,'monotone');trail=new
   elif old_upper is not None and idx>=old_upper:trail=lower;entries[i]+=1
   if trail is not None:
    active[i]+=1;weight_sum[i]+=.015/sig
   if i>=40 and i+1<N and col[i+1] is None:
    k=i+1-41
    if hold['eligible_equal'] is None or k<hold['eligible_equal']:hold['eligible_equal']=k
    if trail is not None and (hold['trend'] is None or k<hold['trend']):hold['trend']=k
 for k in hold:
  ar=a['arms'][k];ck(hold[k]==ar['completed_sessions_before_hold'] and ar['status']=='HOLD_UNKNOWN_PATH' and ar['reason']=='HELD_RETURN_UNKNOWN' and 'costs' not in ar,'held_missing')
 e=eligible[40:-1];v=active[40:-1];cap=sum(w/n0>2 for w,n0 in zip(weight_sum[40:-1],e) if n0)
 for k,x in [('eligible_count_min',min(e)),('eligible_count_max',max(e)),('mean_eligible_count',statistics.mean(e)),('mean_active_count',statistics.mean(v)),('model_signal_entries',sum(entries[40:-1])),('model_signal_exits',sum(exits[40:-1])),('model_target_cap_days',cap)]:cmp(x,a[k],k)
 years=(date(ds[-1])-date(ds[40])).days/365.2425;cmp(years,a['calendar_years'],'calendar_years')
 ck(a['status']=='HOLD_TREND_PATH_UNKNOWN' and a['input_sessions']==N and a['warmup_sessions']==41 and a['scheduled_evaluation_sessions']==N-41 and a['evaluation_first_date']==ds[41] and a['evaluation_last_date']==ds[-1] and a['real_execution'] is False,'scope')
 for tag in ('market','cash'):
  for bp in (0,5,10,25):
   vals=[v[0] if tag=='market' else v[1] for v in mrf[41:]]
   if tag=='market' and bp:vals[0]=(1+vals[0])*(1-bp/10000)-1
   logw=peak=0.;dd=0.
   for x in vals:
    logw+=math.log1p(x);peak=max(peak,logw);dd=min(dd,math.expm1(logw-peak))
   ex=[x-y[1] for x,y in zip(vals,mrf[41:])];sig=statistics.stdev(ex)
   metrics={'sessions':len(vals),'cagr_calendar':math.expm1(logw/years),'ann_vol_252':statistics.stdev(vals)*math.sqrt(252),'sharpe_excess_252':statistics.mean(ex)/sig*math.sqrt(252) if sig else None,'max_daily_close_dd':dd,'worst_daily_total':min(vals),'ann_target_drift_l1_calendar':1/years if tag=='market' else 0.,'mean_gross_exposure':1. if tag=='market' else 0.,'max_gross_exposure':1. if tag=='market' else 0.,'positive_cash_days':len(vals) if tag=='cash' else 0,'borrow_days':0}
   for k,x in metrics.items():cmp(x,a['arms'][tag]['costs'][str(bp)][k],tag+'_'+k)
 print(json.dumps({'status':'PASS_SCOPED_HOLD_RECONSTRUCTION' if not bad else 'HOLD_INDEPENDENT_DISAGREEMENT','checks':n,'mismatches':sum(bad.values()),'categories':dict(bad),'max_absolute_errors':dict(worst),'held_unknown_completed_counts':hold,'industry_missing_cells':miss,'calendar_sessions':N,'source_gets':0,'actual_stdout_sha256':sha(ab),'primary_status':a['status'],'diagnostics_only':{'eligible_min':min(e),'eligible_max':max(e),'active_mean':statistics.mean(v),'eligible_mean':statistics.mean(e),'entries':sum(entries[40:-1]),'exits':sum(exits[40:-1]),'cap_days':cap}},sort_keys=True))
try:run(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
except BaseException as e:print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'checks':n,'mismatches':sum(bad.values()),'categories':dict(bad)}));sys.exit(2)
