import ast,hashlib,gzip,json,sys,subprocess,random
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
from collections import defaultdict
D=Path(__file__).parent; A=Path.home()/'df-fr-pfr23-cross-flow-20261231-private'
sys.path.insert(0,str(A));import study_r1 as S
checks=0; defects=[]
def ck(v):
 global checks
 assert v;checks+=1
def reject(fn,reason):
 try:fn()
 except S.Hold as e:ck(str(e)==reason)
 else:raise AssertionError(reason)
def accepted_defect(fn,name):
 try:fn()
 except S.Hold:raise AssertionError('expected original counterexample accepted')
 else:defects.append(name)
raw=(A/'native_parser.py').read_bytes()
ck(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='5086b49c0b57a11dff3c2c711b5b12252d92ba9c')
# Pure source only, no network modules or system execution in authored studies.
for f in ['native_parser.py','study.py','study_r1.py']:
 tree=ast.parse((A/f).read_text())
 names=[x.name for n in ast.walk(tree) if isinstance(n,ast.Import) for x in n.names]+[n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)]
 ck(all(x.split('.')[0] in {'hashlib','json','random','sys','dataclasses','fractions','pathlib','native_parser','decimal'} for x in names))
old=(A/'study.py').read_text();new=(A/'study_r1.py').read_text();ck(old.replace(" R0."," R1.").replace("PFR23_R0_","PFR23_R1_").replace("'V':'0'","'V':{0:'0',50:'0.5',100:'1'}[buy]")==new)
# Replay isolated and compare entire bytes, decompressed raw rows and fixed receipts.
run=D/'replay_r1';p=subprocess.run([sys.executable,'-B',str(A/'study_r1.py'),str(run)],capture_output=True,check=True)
for f in ['plan.json','receipt.json','synthetic_rows.json']:
 ck((run/f).read_bytes()==(A/'run2'/f).read_bytes())
ck(gzip.decompress((A/'run2/synthetic_rows.json.gz').read_bytes())==(run/'synthetic_rows.json').read_bytes())
ck(gzip.decompress((A/'run1/synthetic_rows.json.gz').read_bytes())==(A/'run1/synthetic_rows.json').read_bytes())
r=json.loads((run/'receipt.json').read_text());o=json.loads((A/'run1/receipt.json').read_text())
ck(r['worlds']==o['worlds']);ck(r['controls']==23 and r['rows']==3600 and r['market_requests']==r['real_data_reads']==r['real_orders']==0)
rows=json.loads((run/'synthetic_rows.json').read_text())
groups=defaultdict(list)
for row in rows:
 groups[row['world']].append(row)
 keys=('label','cut_ns','seed','world','features','intent','plan_sha256')
 ck(S.digest({k:row[k] for k in keys})==row['decision_sha256'])
 ck(row['cut_ns']==(row['label']+61000)*1000000)
 fs={k:F(v) for k,v in row['features'].items()};ck(fs['cross_flow']==fs['um_flow']-fs['spot_flow'])
 ck(row['intent']=={a:int(fs[a]>F(1,2)) for a in ('spot_flow','um_flow','cross_flow')}|{'cash':0})
 y=row['outcome_bps'];mid1=F(10000);mid2=F(10000+y);half=F(S.PLAN['halfspread_bps'][row['world']],10000)
 ask=mid1*(1+half);bid=mid2*(1-half);fee=(ask+bid)/mid1*S.PLAN['fee_bps'][row['world']]
 g=(mid2-mid1)/mid1*10000;price=(bid-ask)/mid1*10000
 ck((F(row['gross_bp']),F(row['priced_bp']),F(row['fee_bp']),F(row['net_bp']))==(g,price,fee,price-fee))
for world,g in groups.items():
 ck(len(g)==1200 and len({(x['seed'],x['label']) for x in g})==1200)
 for a in S.PLAN['comparators']:
  v=r['worlds'][world][a]
  ck(v['trades']==sum(x['intent'][a] for x in g))
  ck(v['mean_net_bp_per_window']==float(sum(F(x['net_bp'])*x['intent'][a] for x in g)/1200))
for a,b in zip(groups['predictive'],groups['wide_cost']):
 ck((a['seed'],a['label'],a['features'],a['intent'],a['outcome_bps'],a['gross_bp'])==(b['seed'],b['label'],b['features'],b['intent'],b['outcome_bps'],b['gross_bp']))
 ck(F(b['net_bp'])<F(a['net_bp']))
for a,b in zip(groups['predictive'],groups['null']):
 ck((a['seed'],a['label'],a['features'],a['intent'])==(b['seed'],b['label'],b['features'],b['intent']))
 ck(F(a['outcome_bps'])-F(b['outcome_bps'])==8*F(a['features']['spot_flow'])+24*F(a['features']['cross_flow']))
# Directed controls beyond author set.
l=600000;s=S.fact('SPOT',l,-1);u=S.fact('UM_LINEAR',l,1,150,500);cut=(l+61000)*1000000
ck(S.feature([u,s,s,u],l,cut)==S.feature([s,u],l,cut))
reject(lambda:S.feature([s,replace(u,segment='WRONG')],l,cut),'CONTINUITY')
reject(lambda:S.feature([s,replace(u,wire=u.wire.replace('"Q": "100"','"Q": "100", "Q": "100"'))],l,cut),'DUPLICATE_JSON_KEY')
reject(lambda:S.feature([s,replace(u,wire=u.wire.replace('"Q": "100"','"Q": "NaN"'))],l,cut),'RATIONAL_TEXT')
reject(lambda:S.feature([s,replace(u,wire=u.wire.replace('"s": "SYNTHQ"','"s": "WRONG"'))],l,cut),'SYMBOL')
reject(lambda:S.feature([s,u],l,cut+1),'DECISION_PLAN')
reject(lambda:S.feature([s,replace(u,witnessed_ns=cut+1)],l,cut),'INCOMPLETE_PAIR')
e=S.quotes(F(10000),cut+60000000000,1);z=S.quotes(F(10001),e.event_ns+60000000000,1)
reject(lambda:S.mature_outcome(replace(e,event_ns=cut),z,cut,1),'OUTCOME_CLOCK')
reject(lambda:S.mature_outcome(e,replace(z,witnessed_ns=z.event_ns),cut,1),'HOLD_EXECUTION_FEASIBILITY')
reject(lambda:S.mature_outcome(e,replace(z,cohort='other'),cut,1),'HOLD_EXECUTION_FEASIBILITY')
ck(F(-1)*(101-102)-F(-1)*103*F(1,1000)==F(1103,1000))
ck(F(1103,1000)-F(4,100)-F(6,5)==F(-137,1000))
# Known synthetic clock mapping means an event after cutoff cannot already have been witnessed.
future_s=S.fact('SPOT',l,-1,offset=4000,wit_ms=400)
future_u=S.fact('UM_LINEAR',l,1,offset=4050,wit_ms=500)
ck(future_s.event*1000000>cut and future_u.event*1000000>cut)
accepted_defect(lambda:S.feature([future_s,future_u],l,cut),'SYNTHETIC_EVENT_AFTER_CUT_ACCEPTED')
# Fee supplied to pure helper can be negative; generated worlds only use positive fees.
accepted_defect(lambda:S.mature_outcome(e,z,cut,-1),'NEGATIVE_FEE_ACCEPTED_OUTSIDE_FIXED_PLAN')
print(json.dumps({'status':'HOLD_SYNTHETIC_CAUSAL_GENERALIZATION','deterministic_replay':'PASS','checks':checks,'author_controls':23,'synthetic_rows':3600,'defects':defects,'real_data_reads':0,'market_requests':0,'real_orders':0,'financial_efficacy':'NOT_RUN'},sort_keys=True))
