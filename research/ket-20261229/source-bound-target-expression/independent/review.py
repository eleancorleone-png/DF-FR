import hashlib,json,sqlite3,sys,math
from fractions import Fraction as F
from pathlib import Path
p=Path(sys.argv[1]);d=p/'ket-target-run';k=p/'ket03-run'; checks=0;bad=[]
def ck(name,ok):
 global checks
 checks+=1
 if not ok:bad.append(name)
def sha(b):return hashlib.sha256(b).hexdigest()
def can(o):return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def read(q):return json.loads(q.read_bytes())
def pinned(q,h):
 ck('pin_'+q.name,sha(q.read_bytes())==h)
 return read(q)
def prev(m):return m-1 if m%100>1 else m-89
def rat(s):
 f=F(s);ck('canonical_rational',s==f'{f.numerator}/{f.denominator}' and 0<=f<=1)
 return f
try:
 r=pinned(d/'receipt.json','0495d55999da2ca98345ef48f62b9ec884734c00a4a96b87f4ed215038ada152')
 ck('helper',sha((p/'ket_target_expression.py').read_bytes())=='2493195dd6567361d55a09c90f0a13c50b961ed8750785c24e9593dcfb3da7a7')
 panel=pinned(k/'panel-private.json','7fa562c804a89a16663177f9e65c65b236012535e5d9f127fedb94a3b9d60ab2')
 old=pinned(k/'receipt.json','d82b6602c4e13ebc1391c17151b214d4a0568d79959eaa7ab049d97181c9c7e3')
 oldsyn=pinned(p/'ket06-run/spec.json','bc706589661bd1ad137922499def9b2c947bf120bb63af905b1685a906cf6e4d')
 src=p/'candidate/src/df_fr_runtime'
 ck('old_synth_contract',oldsyn['schema']=='df-fr/synthetic-portfolio-target-expression/v0.1' and sha((src/'portfolio_target.py').read_bytes())==oldsyn['implementation_sha256'] and sha((src/'faber_kernel.py').read_bytes())==oldsyn['kernel_sha256'])
 ck('source_binding',r['source_sha256']==panel['source_sha256']==old['source_sha256']=='1eb28f260f86ea45f67271a1587e5dd2bf7739809992f34fa566683f953a028f' and r['panel_sha256']==old['panel_sha256'])
 dates=panel['dates'];ticks=panel['ticks']
 ck('panel_dimensions',len(dates)==len(ticks)==72 and all(len(x)==10 for x in ticks))
 ck('calendar',dates[0]==201901 and dates[-1]==202412 and all(prev(b)==a for a,b in zip(dates,dates[1:])))
 bodies={}
 for key,pub in r['policies'].items():
  q=d/(key+'-targets-private.json');raw=q.read_bytes();x=json.loads(raw);b=x['body'];bodies[key]=b
  ck('file_hash',sha(raw)==pub['private_file_sha256'] and len(raw)==pub['private_bytes'])
  ck('body_hash',sha(can(b))==x['target_expression_sha256']==pub['target_expression_sha256'] and can(x)==raw)
  ck('schema',b['schema']=='df-fr/source-bound-monthly-portfolio-targets/v0.1' and b['scope']=='EXPOSED_HISTORICAL_TARGET_ONLY_RESEARCH' and b['decision_eligible'] is False and b['real_execution_authorized'] is False)
  ck('source',b['source']=={'source_sha256':r['source_sha256'],'panel_sha256':r['panel_sha256'],'source_kind':'EXPOSED_HISTORICAL_REFERENCE_TOTAL_RETURN','historical_vintage_availability':'UNKNOWN'})
  ck('mechanism',b['mechanism']==pub['mechanism'] and b['mechanism']['implementation_sha256']==oldsyn['kernel_sha256'])
  ck('clock_contract',b['calendar']=='MONTHLY_PRECEDING_OBSERVATION_LABEL_NOT_AVAILABLE_AT' and b['cash_sleeve']=='RESIDUAL_CASH_TARGET' and b['units']['cash_role']=='RESIDUAL_TARGET_ONLY_NO_RETURN_ASSUMPTION')
  ck('shape',len(b['rows'])==60 and len(b['risk_sleeves'])==len(set(b['risk_sleeves']))==10)
  for i,row in enumerate(b['rows'],12):
   ck('row_fields',set(row)=={'effective_month','last_observation_month','available_at','risk_weights','cash_weight'})
   ck('clock',row['effective_month']==dates[i] and row['last_observation_month']==dates[i-1]==prev(dates[i]) and row['available_at'] is None)
   w=[rat(x) for x in row['risk_weights']];c=rat(row['cash_weight'])
   ck('simplex',len(w)==10 and sum(w)+c==1 and c==0)
   denom=10 if key=='equal' else 3
   ck('equal_selected',sum(x!=0 for x in w)==denom and all(x in (0,F(1,denom)) for x in w))
 ck('identities',set(bodies)=={'strict','hold5','equal'} and len(set(x['target_expression_sha256'] for x in r['policies'].values()))==3)
 ck('same_sleeves',bodies['strict']['risk_sleeves']==bodies['hold5']['risk_sleeves']==bodies['equal']['risk_sleeves'])
 held=set()
 for i in range(12,72):
  # Denominator common for all names. Use integer products scaled to 12 months,
  # so rank is exact without evaluating any period outcome or economic metric.
  ranks=sorted(range(10),key=lambda j:(-sum(math.prod(10000+ticks[z][j] for z in range(i-n,i))*10000**(12-n) for n in (1,3,6,9,12)),j))
  retained=held.intersection(ranks[:5])
  for j in ranks:
   if len(retained)==3:break
   retained.add(j)
  held=retained
  for key,expected in [('strict',set(ranks[:3])),('hold5',held),('equal',set(range(10)))]:
   actual={j for j,v in enumerate(bodies[key]['rows'][i-12]['risk_weights']) if F(v)>0}
   ck('membership',actual==expected)
 db=d/'admission-refusal.sqlite';h=sha(db.read_bytes());ck('db_hash',h==r['private_empty_db_sha256'])
 c=sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True)
 ck('integrity',c.execute('PRAGMA integrity_check').fetchone()[0]=='ok')
 tables={x[0] for x in c.execute("select name from sqlite_master where type='table'")}
 counts={n:c.execute('select count(*) from '+n).fetchone()[0] for n in ('tasks','receipts') if n in tables}
 ck('empty_registry',counts=={'tasks':0,'receipts':0});c.close()
 ck('db_unchanged',sha(db.read_bytes())==h)
 ck('scope',r['economic_runs']==r['new_scientific_results']==r['real_orders']==0 and r['taskstore_refused_all'] is True)
 ck('unchanged_panel',sha((k/'panel-private.json').read_bytes())==r['panel_sha256'])
 ck('unchanged_old',sha((k/'receipt.json').read_bytes())==r['ket03_receipt_sha256'])
 print(json.dumps({'status':'PASS_SCOPED_TARGET_ONLY_INDEPENDENT' if not bad else 'HOLD_MISMATCH','checks':checks,'mismatches':bad,'membership_checks':180,'policy_count':3,'months_each':60,'risk_sleeves':10,'empty_db_counts':counts,'empty_db_sha256':h,'original_receipt_sha256':sha((d/'receipt.json').read_bytes()),'scope':'Read-only immutable evidence; integer common-denominator past-prefix rank and exact rational target membership; no raw or per-date output, source vintage UNKNOWN, no Worker invocation, scoring or admission. DB zero rows plus original refusal receipt, no independent reattempt.'},sort_keys=True))
except Exception:
 print(json.dumps({'status':'HOLD_EXCEPTION','checks':checks,'mismatches':bad}));sys.exit(1)
sys.exit(bool(bad))

