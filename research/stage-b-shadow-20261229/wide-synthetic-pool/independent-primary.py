import json,hashlib,sqlite3,collections,math,os,zipfile,csv,base64
from pathlib import Path
from fractions import Fraction as F
R=Path(__file__).resolve().parent
B=R.parent/'df-fr-ura234-increment-20261229-private'/'candidate'
count=0
def ck(v,msg):
 global count
 count+=1
 if not v:raise AssertionError(msg)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(n):return json.loads((R/n).read_bytes())
pre=read('prelock.json')
for k,n in [('protocol_file_sha256','protocol.json'),('run_sha256','run.py'),('runspec_file_sha256','runspec.json'),('source_map_sha256','source-map.json')]:ck(sha(R/n)==pre[k],n)
m=read('source-map.json')
for n,h in m['base'].items():ck(sha(B/n)==h,'old source '+n)
for n,h in m['new'].items():ck(sha(R/'candidate'/n)==h,'new source '+n)
changes={n for n,h in m['new'].items() if m['base'].get(n)!=h}
ck(changes==set(m['changed']),'changed list')
for n in ['registry.py','worker.py','task_store.py','typed_rank_compute.py','typed_rank_contract.py','typed_rank_generator.py','typed_rank_fast_kernel.py','typed_rank_batch_compute.py','typed_rank_batch_contract.py']:ck(m['base']['src/df_fr_runtime/'+n]==m['new']['src/df_fr_runtime/'+n],'core unchanged '+n)
wheel=next((R/'dist').glob('df_fr_runtime*.whl'));wr=read('wheel-receipt.json')
ck(sha(wheel)==wr['wheel_sha256'],'wheel hash')
with zipfile.ZipFile(wheel) as z:
 for n,d in m['new'].items():
  if n.startswith('src/df_fr_runtime/'):ck(hashlib.sha256(z.read(n[4:])).hexdigest()==d,'wheel '+n)
site=R/'venv/lib/python3.12/site-packages'
for n,d in m['new'].items():
 if n.startswith('src/df_fr_runtime/'):ck(sha(site/n[4:])==d,'installed '+n)
p=read('protocol.json');s=read('runspec.json');t=read('task-status.json');q=t['receipt'];r=q['result'];ck(digest(r)==q['result_sha256'],'result sha')
ck(q['esa_granted'] is False and q['decision_eligible'] is False and q['real_execution_authorized'] is False and not q['historical_data_access'] and q['new_market_requests']==0 and q['real_orders']==0,'receipt scope')
ck(r['scientific_result'] is False and r['real_market_data'] is False and r['formal_qualification']=='NOT_EVALUATED' and r['no_frozen_oos_read'] and r['independent_financial_evidence']=='NOT_ESTABLISHED','result scope')
ck(sha(R/'candidate/src/df_fr_runtime/wide_shadow.py')==s['implementation_sha256'] and digest(p)==s['protocol_sha256'],'source pins')
scenes=r['scenes'];names=[a[0] for a in p['scenes']]
for n,seed,h in p['scenes']:
 rows=scenes[n];ck(len(rows)==120 and digest(rows)==h,'scene '+n)
 for i,x in enumerate(rows):
  ck(x[:3]==[1735862400000+60000*i,1735862400000+60000*(i+1)-1,1735862400000+60000*(i+1)] and x[3]==(rows[i-1][6] if i else x[6]) and x[4]==max(x[3],x[6])+1 and x[5]==min(x[3],x[6])-1 and 900<=x[6]<=1100 and x[7]==3125,'row clock')
  if seed%4==0:ck(x[6]==950+seed%101,'flat')
  if seed%4==1:ck(x[6]==1050-abs((i+seed%200)%200-100),'reversal')
  if seed%4==2:ck(x[6]==1020-abs((i+seed%80)%80-40)+(1 if i%2 else -1)*(1+seed%7),'alternating')
def evalast(a,typ,f,depth=0):
 ck(type(a) is list and a and depth<=4,'ast')
 if a[0]=='term':
  ck(len(a)==3 and a[1]==typ,'term')
  if typ=='b':ck(type(a[2]) is bool,'bool');return a[2]
  ck(a[2] in ('body','delta1','delta5','0','1','-1'),'numeric');return f[a[2]] if a[2] in f else int(a[2])
 op=a[0]; types={'add':('n','nn'),'sub':('n','nn'),'abs':('n','n'),'gt':('b','nn'),'lt':('b','nn'),'and':('b','bb'),'or':('b','bb'),'not':('b','b')};out,ins=types[op];ck(out==typ and len(a)==len(ins)+1,'typed')
 v=[evalast(x,k,f,depth+1) for x,k in zip(a[1:],ins)]
 if op=='add':return v[0]+v[1]
 if op=='sub':return v[0]-v[1]
 if op=='abs':return abs(v[0])
 if op=='gt':return v[0]>v[1]
 if op=='lt':return v[0]<v[1]
 if op=='and':return v[0] and v[1]
 if op=='or':return v[0] or v[1]
 return not v[0]
def sig(a,rows,lag):
 return [None if j-lag<5 else evalast(a,'b',{'body':rows[j-lag][6]-rows[j-lag][3],'delta1':rows[j-lag][6]-rows[j-lag-1][6],'delta5':rows[j-lag][6]-rows[j-lag-5][6]}) for j in range(120)]
def aid(a):return digest({'grammar':'M12_S0_TYPED_BOOL_V1','decision_ms':60000,'ast':a})
g=r['generation'];ck(g['seed']==62129 and len(g['attempts'])==48 and g['fixture']==digest(scenes[names[0]]),'generation')
seen_structure=set();parent=set();counts=collections.Counter();seen_behavior={};pool=[]
def add(a,label,attempt):
 i=aid(a);seq=[sig(a,scenes[n],1) for n in names[:3]];b=digest(seq)
 if b in seen_behavior:return i,b,seen_behavior[b],False
 seen_behavior[b]=i;pool.append({'id':i,'ast':a,'label':label,'attempt':attempt,'behavior_sha256':b,'static_per_scene':all(len(set(y for y in z if y is not None))<=1 for z in seq),'admission':'RESEARCH_ONLY_RETAINED','qualification':'NOT_EVALUATED'})
 return i,b,i,True
add(['term','b',False],'CASH_REFERENCE',None);add(['term','b',True],'FIXED_LONG_REFERENCE',None)
for ix,(a,o) in enumerate(zip(g['attempts'],r['outcomes']),1):
 ck(a['attempt']==o['attempt']==ix and a['seed']==g['seed'] and a['parents']==o['parents'] and all(j in parent and j<ix for j in a['parents']),'attempt parents')
 k=a['outcome'];counts[k]+=1
 ck(o['generation_outcome']==k,'generation outcome')
 if k=='ACCEPTED':
  i,b,rep,v=add(a['ast'],'GENERATED',ix);ck(i==a['id']==o['id'] and i not in seen_structure,'accepted identity')
  seen_structure.add(i);parent.add(ix)
  seq=sig(a['ast'],scenes[names[0]],0);ck(digest(seq)==a['behavior_sha'] and sum(v is True for v in seq)==a['true_count'],'generation signal')
  ck(o['behavior_sha256']==b and o['representative_id']==rep and o['status']==('RESEARCH_RETAINED' if v else 'BEHAVIOR_DUPLICATE'),'disposition')
 elif k=='DUPLICATE':ck(a['id'] in seen_structure and o['status']=='STRUCTURAL_DUPLICATE','duplicate')
 else:ck(k=='REJECTED' and o['status']=='GENERATION_REJECTED','reject')
ck(dict(counts)=={k:v for k,v in g['counts'].items() if v},'generation counters')
ck(pool==r['candidate_pool'] and digest({'scope':p['scope'],'reps':pool,'outcomes':r['outcomes']})==r['pool_lock_sha256'],'pool lock')
reasons=('WARMUP','HOLD_POSITION','FLAT','ZERO_SIZE','MIN_NOTIONAL','CASH_BUDGET','INVENTORY','OK')
def ledger(rows,seq):
 out=[];cash=10**13;base=0;depth=collections.defaultdict(int)
 for x,z in zip(rows,seq):
  c=x[6];u=-1 if z is None else int(z);cb=cash;bb=base
  buy=u==1 and base==0;sell=u==0 and base>0;reason=0 if u<0 else (1 if u==1 else 2)
  action=w=q=px=fee=rem=prev=avail=0
  if buy or sell:
   reason=3;req=cash//(c*1000000) if buy else base;quote=c*100+(5 if buy else -5)
   if req>0:
    reason=4
    if req*quote*1000>=10**9:
     reason=5 if buy else 6
     if (not buy or req*quote*1001<=cash) and (not sell or req<=base):
      reason=7;action=1 if buy else -1;w=req;px=quote
      key=(0 if buy else 1,c);prev=depth[key];avail=2000-prev;q=min(w,avail);depth[key]+=q;fee=q*px;rem=w-q
      cash+=(-1 if buy else 1)*q*px*1000-fee;base+=q*action
  ck(cash>=0 and 0<=base<=2000,'risk')
  out.append([u,reason,action,cb,bb,w,q,px,fee,rem,prev,avail,cash,base])
 return out
neg=0;orders=0;fees=0;negative_generated=set()
for x,(n,c) in zip(r['cases'],[(n,c) for n in names for c in pool]):
 seq=sig(c['ast'],scenes[n],1);ck(x['candidate']==c['id'] and x['scene']==n and x['signal_sha256']==digest(seq),'case identity')
 l=ledger(scenes[n],seq);ck(len(x['ledger'])==120,'ledger len')
 for a,b in zip(l,x['ledger']):
  for av,bv in zip(a,b):ck(av==bv,'step value')
 eqs=[a[12]+a[13]*row[6]*100000 for a,row in zip(l,scenes[n])];peak=10**13;dd=F(0)
 for eq in eqs:peak=max(peak,eq);dd=max(dd,F(peak-eq,peak))
 ret=F(eqs[-1]-10**13,10**13);fee=sum(a[8] for a in l);order=sum(a[2]!=0 for a in l)
 if ret<0:
  neg+=1
  if c['label']=='GENERATED':negative_generated.add(c['id'])
 orders+=order;fees+=fee
 want={'rows':120,'ledger_sha256':digest(l),'return_exact':str(ret),'drawdown_exact':str(dd),'residual_base_lot':l[-1][13],'fee8':fee,'order_count':order}
 ck(x['metrics']==want,'metrics')
 risk={'reason_counts':dict(collections.Counter(reasons[a[1]] for a in l)),'orders':order,'zero_fills':sum(a[2]!=0 and a[6]==0 for a in l),'partial_fills':sum(a[6]>0 and a[9]>0 for a in l),'max_inventory_lot':max(a[13] for a in l),'min_cash8':min(a[12] for a in l)}
 ck(x['risk']==risk,'risk diagnostics')
ck(len(r['cases'])==len(pool)*4,'case count')
ck(r['counters']=={'attempts':48,'unique_accounts':len(pool),'generated_representatives':len(pool)-2,'case_count':len(pool)*4,'ledger_steps':len(pool)*480,'risk_guard_controls':2,'static_accounts':sum(c['static_per_scene'] for c in pool)},'counts')
ck(r['risk_rejections']==[{'case':k,'reason':'STATE','state_unchanged':True} for k in ('negative_cash','excess_inventory')],'negative guard receipt')
z=r['resources'];ck(all(math.isfinite(v) and v>0 for v in z.values()) and abs(z['steps_per_second']-r['counters']['ledger_steps']/z['primary_elapsed_seconds'])<1e-6,'resource math')
db=R/'task.sqlite';before=sha(db)
with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as con:
 ck(con.execute('pragma integrity_check').fetchone()[0]=='ok','db integrity')
 a=con.execute('select task_key,spec_sha,payload,state from tasks').fetchall();ck(len(a)==1 and a[0][0]==t['task_key'] and a[0][1]==digest(s) and json.loads(a[0][2])==s and a[0][3]=='COMPLETED','task')
 b=con.execute('select task_key,result,result_sha from receipts').fetchall();ck(len(b)==1 and b[0][0]==t['task_key'] and json.loads(b[0][1])==q and b[0][2]==digest(q),'receipt')
 ck(con.execute('select generation,worker_id,claim_state from fixture_worker_claims').fetchall()==[(2,'wide-recovered','COMMITTED')],'claim')
 ck(con.execute('select count(*) from research_assets').fetchone()[0]==0 and con.execute('select count(*) from research_revocations').fetchone()[0]==0,'registry no entries')
ck(sha(db)==before,'db unchanged')
ck(read('first-claim.json')['generation']==1 and read('claimed-skip.json')['attempted']==0 and read('fence.json')['status']=='PURE_FIXTURE_FENCED' and read('worker-receipt.json')['attempted']==1 and read('repeat-drain.json')['attempted']==0 and read('registry-refusal.json')['reason']=='RESEARCH_EXPERIMENT_NOT_ASSET_ADMISSION' and read('duplicate-admission.json')['status']=='ALREADY_ADMITTED','actual control receipts')
out={'status':'PASS_SCOPED_INDEPENDENT_SYNTHETIC_ARITHMETIC','checks':count,'source_map_sha256':sha(R/'source-map.json'),'wheel_sha256':sha(wheel),'task_db_sha256':before,'result_sha256':digest(r),'receipt_sha256':digest(q),'generation_counts':dict(counts),'counters':r['counters'],'negative_case_count':neg,'negative_generated_accounts':len(negative_generated),'orders_virtual':orders,'fees8_virtual':fees,'only_static_accounts_are_controls':all(c['label']!='GENERATED' for c in pool if c['static_per_scene']),'real_orders':0,'no_worker_reexecution':True,'independent_financial_evidence':'NOT_ESTABLISHED','limitations':'exact arithmetic on existing artificial data and receipt; no external source/real time, no shared liquidity, no native precision or full B acceptance'}
print(json.dumps(out,sort_keys=True))
with (R/'independent-primary.json').open('x') as f:json.dump(out,f,sort_keys=True)

