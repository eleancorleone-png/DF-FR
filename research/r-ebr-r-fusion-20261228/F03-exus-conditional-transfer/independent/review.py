import csv,io,zipfile,hashlib,json,math,re,sys,random,statistics,itertools
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D,getcontext
from collections import Counter
getcontext().prec=45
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
 need(p.is_file() and not p.is_symlink(),'regular_file')
 return p.read_bytes()
def cmp(a,b,k):
 e=abs(float(a)-float(b));worst[k]=max(worst[k],e);ck(math.isclose(float(a),float(b),rel_tol=2e-10,abs_tol=2e-11),k)
def mean(x):return sum(x)/len(x)
def dec(x):return D(x.numerator)/D(x.denominator)
def index(s):y,m=divmod(int(s),100);need(1<=m<=12,'month_valid');return y*12+m-1
def ym(i):y,m=divmod(i,12);return y*100+m+1
def unzip(raw,enc):
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  ii=z.infolist();need(len(ii)==1 and not ii[0].is_dir() and ii[0].file_size<=32000000 and z.testzip() is None,'zip_crc')
  return list(csv.reader(io.StringIO(z.read(ii[0]).decode(enc))))
def fraction(s):
 try:x=F(s)
 except (ValueError,ZeroDivisionError):return None
 return x if x>-100 and x not in (F('-99.99'),F(-999)) else None
DOM=(1,4);OP=(1,2,3,4);SIZES=(1,2);COST=(0,.001,.0025,.005)
ALL=list(itertools.product(SIZES,OP,OP));HELD=list(itertools.product(SIZES,DOM,OP))
TRAIN=list(range(index(199107),index(201306)+1));EVAL=list(range(index(201407),index(202406)+1))
def path(rows,rf,b,o,cost,dates):
 # Direct Fraction state, weight vectors keyed by (size,BM,OP), plus RF key None.
 tgt={k:F(0) for k in HELD+[None]}
 if o==0:tgt[None]=F(1)
 elif o==5:
  for s,z in itertools.product(SIZES,OP):tgt[s,b,z]=F(1,8)
 else:
  for s in SIZES:tgt[s,b,o]=F(1,2)
 prev={k:F(int(k is None)) for k in tgt}; wealth=peak=D(1);dd=D(0);ln=[];gl=[];net=[];turn=[]
 for m in dates:
  w=tgt if ym(m)%100==7 else prev
  ret={**rows[m],None:rf[m]};g=sum(w[k]*ret[k] for k in w);t=sum(abs(w[k]-prev[k]) for k in w);v=(1+g)*(1-F(str(cost))*t)
  prev={k:w[k]*(1+ret[k])/(1+g) for k in w}
  ck(v>0 and sum(prev.values())==1 and (ym(m)%100==7 or t==0),'annual_rebalance_drift')
  wealth*=dec(v);peak=max(peak,wealth);dd=min(dd,wealth/peak-1);ln.append(dec(v).ln());gl.append(dec(1+g).ln());net.append(float(v-1));turn.append(t)
 return ln,{'annual_net_log':12*mean(ln),'annual_gross_log':12*mean(gl),'annual_fee_log':12*mean([a-b for a,b in zip(ln,gl)]),'annual_L1':12*mean(turn),'annual_vol':math.sqrt(12)*statistics.stdev(net),'max_month_end_dd':dd,'terminal_wealth':wealth}
PIN='de396e3966f799941c288b8d3865306a9bbe57cc6a6cd96b41d369e97fe43887'
RF='fc9e41cc3b66c62fa8f565a01fb4c8c0d7962c777303c46b8ab7102190b98ea2'
US='807d4938d62c029daf0627c1f2143d1db80edbcaea14ddcf37db0b5cfd23e791'
METHOD='3bb881e9d2b3c7fd73f07496ead3c23d523f3c9562e09abf7c0a6ed5edcb88b3'
def main(root,rfpath,usfile):
 src=read(root/'source.zip');cash=read(rfpath);lock_b=read(root/'actual/selection-lock-private.json');agg_b=read(root/'actual/aggregate.json');attempt=read(root/'attempt.json');us_b=read(usfile)
 need(sha(src)==PIN and sha(cash)==RF and sha(us_b)==US,'source_pins')
 a=json.loads(agg_b);lock=json.loads(lock_b);old=json.loads(us_b)['training_lock_summary']
 need(a['source_sha256']==PIN and a['old_rf_sha256']==RF and a['prior_us_aggregate_sha256']==US and a['locked_sha256']==sha(lock_b) and lock['US_transfer']==old and a['f02_study_sha256']==METHOD and a['kernel_sha256']=='8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697','actual_binding')
 header=['']
 for s,b,o in ALL:
  extreme=('SMALL' if s==1 else 'BIG')
  if (b,o) in ((1,1),(4,4)):h=extreme+' '+('LoBM LoOP' if b==1 else 'HiBM HiOP')
  else:h=f'ME{s} BM{b} '+('LoOP' if o==1 else 'HiOP' if o==4 else f'OP{o}')
  header.append(h)
 data=unzip(src,'utf-8-sig');marker=False;head=False;started=False;rows={};missing={};wanted=set(TRAIN+EVAL)
 for line in data:
  line=[x.strip().lstrip('\ufeff') for x in line]
  if not marker:
   if len(line)==1 and re.search(r'average\s+value\s+weighted\s+returns\s*[-]+\s*monthly',line[0],re.I):marker=True
   continue
  if not head:
   if len(line)==33:need(line==header,'joint_header');head=True
   continue
  if len(line)!=33 or not re.fullmatch('[0-9]{6}',line[0]):
   if started:break
   continue
  started=True;m=index(line[0])
  if m not in wanted:continue
  need(m not in rows,'joint_unique');vals={k:fraction(v) for k,v in zip(ALL,line[1:])}
  for k in HELD:need(vals[k] is not None,'held_cell_complete')
  rows[m]={k:vals[k]/100 for k in HELD};missing[m]=sum(vals[k] is None for k in ALL if k not in HELD)
 need(set(rows)==wanted and len(TRAIN)==264 and len(EVAL)==120,'joint_window')
 need(sum(missing[m] for m in TRAIN)==a['unused_missing_train'] and sum(missing[m] for m in EVAL)==a['unused_missing_eval'] and a['held_cells']==16,'missing_diagnostics')
 rf={};head=False;started=False
 for line in unzip(cash,'ascii'):
  line=[x.strip() for x in line]
  if line==['','Mkt-RF','SMB','HML','RF']:
   if head:break
   head=True;continue
  if not line or not re.fullmatch('[0-9]{6}',line[0]):
   if started:break
   continue
  need(head and len(line)==5,'rf_header');started=True;m=index(line[0])
  if m not in wanted:continue
  v=fraction(line[4]);need(m not in rf and v is not None,'rf_complete');rf[m]=v/100
 need(set(rf)==wanted,'rf_calendar')
 modes={'KNOWLEDGE':(1,2,4,8),'UNIFORM':(1,1,1,1),'REVERSE_PRIOR':(8,4,2,1)}
 slates=list(itertools.combinations(OP,2));probs={};choices={}
 for mode,weights in modes.items():
  p={s:F(0) for s in slates}
  for i,j in itertools.permutations(OP,2):p[tuple(sorted((i,j)))]+=F(weights[i-1],sum(weights))*F(weights[j-1],sum(weights)-weights[i-1])
  need(sum(p.values())==1 and min(p.values())>0,'prob_norm');probs[mode]=p
 def cid(b,o):
  x={'source_sha256':PIN,'market':'developed_ex_us','bm_quartile':b,'op_quartile':o if o else 'RF','size_weighting':'big/small equal' if o else 'RF100%','source_size_definition':'regional top90/bottom10 cap, region OP/BM quartiles','train':'1991-07..2013-06','eval':'2014-07..2024-06','availability':'June formation; later archival as-filed UNKNOWN, gap12mo','cash_source_sha256':RF,'cost_train_bp':25,'cadence':'July target, monthly drift','method_sha256':METHOD}
  return sha(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
 need(len({cid(b,o) for b in DOM for o in range(5)})==a['identity_recipe_count']==10,'semantic_id_count')
 for b in DOM:
  dev={o:path(rows,rf,b,o,.0025,TRAIN)[1]['annual_net_log'] for o in range(6)}
  for o,v in dev.items():cmp(v,lock['local'][str(b)]['train_net_log'][str(o)],'train_metric')
  for selector in ('local','US_transfer'):
   entries=lock[selector][str(b)]['slates'];ident=lock[selector+'_identity'][str(b)];need(len(entries)==len(ident)==6,'lock_count')
   for slate,e,id_ in zip(slates,entries,ident):
    i,j=slate
    if selector=='local':
     best=i if dev[i]>=dev[j] else j;w=best if dev[best]>dev[0] else 0
    else:w=old[str(b)]['slates'][slates.index(slate)]['winner']
    ck(e['slate']==list(slate) and e['winner']==w and w in (0,i,j),'train_lock_pick')
    for mode in modes:ck(F(e['prob'][mode])==probs[mode][slate],'exact_draw_probability')
    ck(id_=={'slate':list(slate),'offer_identity':[cid(b,i),cid(b,j)],'winner':w,'winner_identity':cid(b,w),'prob':e['prob']} and cid(b,i)!=cid(b,j),'semantic_identity')
    choices[selector,b,slate]=w
 paths={};metrics={}
 for b,o,c in itertools.product(DOM,range(6),COST):
  l,m=path(rows,rf,b,o,c,EVAL);paths[b,o,c]=l;metrics[b,o,c]=m
  for k,v in m.items():cmp(v,a['local']['candidate_cost_metrics'][f'{b}:{o}:{c}'][k],'eval_'+k)
 ck(len(paths)==a['actual_eval_economic_paths']==48,'shared_paths')
 expected={}
 for selector in ('local','US_transfer'):
  actroot=a['local'] if selector=='local' else a['transferred_US_selector']
  for b,c,mode in itertools.product(DOM,COST,modes):
   v=[D(0)]*120;pick=Counter();oall=max(metrics[b,o,c]['annual_net_log'] for o in range(5));stat0=metrics[b,5,c]['annual_net_log'];rf0=metrics[b,0,c]['annual_net_log'];loss1=loss2=D(0);pos=cover=F(0)
   for slate,pr in probs[mode].items():
    w=choices[selector,b,slate];pick[w]+=pr;of=max([rf0]+[metrics[b,x,c]['annual_net_log'] for x in slate]);sel=metrics[b,w,c]['annual_net_log']
    loss1+=dec(pr)*(oall-of);loss2+=dec(pr)*(of-sel);pos+=pr*int(sel>rf0);cover+=pr*int(of>rf0)
    for t,l in enumerate(paths[b,w,c]):v[t]+=dec(pr)*l
   m=12*mean(v);ck(abs(oall-m-loss1-loss2)<D('1e-40') and sum(pick.values())==1,'opportunity_identity')
   exp={'expected_annual_net_log':m,'oracle_all':oall,'oracle_minus_static':oall-stat0,'expected_offer_loss':loss1,'expected_selection_loss':loss2,'expected_positive_selected_probability':pos,'expected_positive_offer_probability':cover}
   act=actroot['budget_opportunity_diagnostics'][f'{b}:{mode}:{c}']
   for k,x in exp.items():cmp(x,act[k],'diagnostic_'+k)
   for o in range(5):ck(F(act['selection_distribution'][str(o)])==pick[o],'selection_distribution')
   expected[selector,b,mode,c]=v
 rng=random.Random(20261228);draws=[[rng.randrange(120) for _ in range(10)] for _ in range(2000)]
 def interval(v,act,k):
  v=[dec(x) if isinstance(x,F) else x for x in v];prefix=[D(0)]
  for x in v+v[:11]:prefix.append(prefix[-1]+x)
  blocks=[prefix[i+12]-prefix[i] for i in range(120)]
  sims=sorted(sum(blocks[j] for j in d)/10 for d in draws)
  cmp(12*mean(v),act['annual_delta'],k+'_mean')
  for q,x in zip((D('.025'),D('.975')),act['ci']):
   i0=1999*q;i=int(i0);cmp(sims[i]*(1-(i0-i))+sims[i+1]*(i0-i),x,k+'_ci')
 contrast_count=0
 for selector in ('local','US_transfer'):
  actroot=a['local'] if selector=='local' else a['transferred_US_selector']
  for c,mode in itertools.product(COST,('KNOWLEDGE','REVERSE_PRIOR')):
   v={b:[x-y for x,y in zip(expected[selector,b,mode,c],expected[selector,b,'UNIFORM',c])] for b in DOM}
   for b in DOM:interval(v[b],actroot['knowledge_contrasts'][f'{b}:{mode}-UNIFORM:{c}'],'knowledge');contrast_count+=1
   interval([(x+y)/2 for x,y in zip(v[1],v[4])],actroot['knowledge_contrasts'][f'EQUAL_DOMAIN:{mode}-UNIFORM:{c}'],'knowledge');contrast_count+=1
  pri=actroot['knowledge_contrasts']['EQUAL_DOMAIN:KNOWLEDGE-UNIFORM:0.0025'];ck(actroot['primary_status' if selector=='local' else 'primary_status_diagnostic']==('SUPPORTED_SCOPED_DESCRIPTIVE' if pri['annual_delta']>=.005 and pri['ci'][0]>0 else 'NOT_SUPPORTED_SCOPED_DESCRIPTIVE'),'primary')
 for mode in modes:
  v={b:[x-y for x,y in zip(expected['US_transfer',b,mode,.0025],expected['local',b,mode,.0025])] for b in DOM}
  for b in DOM:interval(v[b],a['transfer_minus_local'][f'{b}:{mode}:US_TRANSFER-LOCAL:0.0025'],'transfer')
  interval([(x+y)/2 for x,y in zip(v[1],v[4])],a['transfer_minus_local'][f'EQUAL_DOMAIN:{mode}:US_TRANSFER-LOCAL:0.0025'],'transfer')
 for s in SIZES:
  v={b:[rows[m][s,b,4]-rows[m][s,b,1] for m in EVAL] for b in DOM}
  for b in DOM:interval(v[b],a['local']['conditional_gross_spreads'][f'size{s}:bm{b}:highOP-lowOP'],'conditional')
  interval([x-y for x,y in zip(v[4],v[1])],a['local']['conditional_gross_spreads'][f'size{s}:conditional_interaction'],'conditional')
 print(json.dumps({'status':'PASS' if not bad else 'HOLD_INDEPENDENT','checks':n,'mismatches':sum(bad.values()),'categories':dict(bad),'max_absolute_errors':dict(worst),'train_months':len(TRAIN),'eval_months':len(EVAL),'held_cells':len(HELD),'slates_per_domain':6,'training_candidate_paths':12,'eval_candidate_cost_paths':len(paths),'opportunity_diagnostics':48,'knowledge_intervals':contrast_count,'transfer_intervals':9,'conditional_intervals':6,'source_sha256':sha(src),'rf_sha256':sha(cash),'us_aggregate_sha256':sha(us_b),'lock_sha256':sha(lock_b),'aggregate_sha256':sha(agg_b),'attempt_sha256':sha(attempt),'primary_status':a['local']['primary_status'],'source_gets':0},sort_keys=True))
try:main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
except BaseException as e:print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'checks':n,'mismatches':sum(bad.values()),'categories':dict(bad)}));sys.exit(2)
