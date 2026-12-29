# Public path-parameterized derivative of actual independent stdin source; original SHA5fde2a82b680ea21f1d946535d82cb706c491297f79b25c38a8d07e912bed2c4. This derivative was not run.
from pathlib import Path
from fractions import Fraction as F
import json,hashlib,sqlite3,math,zipfile,csv,base64,sys
P=Path(sys.argv[1]).resolve()
H=lambda b:hashlib.sha256(b).hexdigest()
C=lambda d:json.dumps(d,sort_keys=True,separators=(',',':')).encode()
R=json.loads((P/'receipt.json').read_bytes()); D=json.loads((P/'development-task.json').read_bytes()); O=json.loads((P/'observation-task.json').read_bytes())
tasks={D['task_key']:D,O['task_key']:O}; payload={}
for f in ('task.sqlite','mixed-pending.sqlite','verification-copy.sqlite'):
 p=P/f;before=H(p.read_bytes());db=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
 names={x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
 count={n:db.execute('SELECT count(*) FROM '+n).fetchone()[0] for n in ('tasks','receipts','fixture_worker_claims','research_assets') if n in names}
 print('DB',f,db.execute('PRAGMA integrity_check').fetchone(),count,db.execute('SELECT state,count(*) FROM tasks GROUP BY state').fetchall(),db.execute('SELECT generation,claim_state,count(*) FROM fixture_worker_claims GROUP BY generation,claim_state').fetchall())
 for k,s,b,state in db.execute('SELECT task_key,spec_sha,payload,state FROM tasks'):
  assert H(b)==s
  if f!='mixed-pending.sqlite':assert tasks[k]['state']==state and tasks[k]['spec_sha256']==s
  if f=='task.sqlite':payload[k]=json.loads(b)['data']
 for k,b,s in db.execute('SELECT task_key,result,result_sha FROM receipts'):
  assert H(b)==s and json.loads(b)==tasks[k]['receipt'] and H(C(tasks[k]['receipt']['result']))==tasks[k]['receipt']['result_sha256']
 db.close();assert H(p.read_bytes())==before
dev=payload[D['task_key']];obs=payload[O['task_key']];dr=D['receipt'];orr=O['receipt'];dz=dr['result'];oz=orr['result']
assert obs['parent']=={'task_key':D['task_key'],'spec_sha256':D['spec_sha256'],'receipt_sha256':H(C(dr)),'result_sha256':dr['result_sha256'],'generation':1}
assert H(C(dz['lock']))==dz['lock_sha256']==obs['lock_sha256']==oz['lock_sha256']==R['selection_lock_sha256']
assert obs['lock']==dz['lock']==oz['lock'] and oz['parent']==obs['parent']
assert H(C(dr))==R['development_outer_receipt_sha256'] and H(C(orr))==R['observation_outer_receipt_sha256']
assert all(x['role']==phase and x['panel']['availability']=='SYNTHETIC_LOGICAL_CLOCK_ONLY' for x,phase in ((dev,'development'),(obs,'observation')))
assert dev['context']['development_months'][-1]<dev['context']['observation_months'][0] and 'observation_panel' not in dev
checks=0;steps=0;maxerr=0
for x,z,phase in ((dev,dz,'development'),(obs,oz,'observation')):
 ctx=x['context'] if phase=='development' else x['lock']['context']
 cs=x['candidates'] if phase=='development' else x['lock']['observation_candidates']; cache={};behavior={}
 for c in cs:
  comp=c['body'][phase+'_targets'];bid=H(C({'context_sha256':H(C(ctx)),'role':phase,'targets':comp}));behavior[c['id']]=bid
  if bid in cache:continue
  paths=[[F(w) for w in comp['dictionary'][i]] for i in comp['indices']]
  out={}
  for bp in ctx['fee_bp']:
   prev=[F(0)]*(len(paths[0])-1)+[F(1)]; nw=gw=pk=F(1);dd=t=fees=F(0)
   for w,raw in zip(paths,x['panel']['ticks']):
    r=[F(v,10000) for v in raw];gross=sum(a*b for a,b in zip(w,r));turn=sum(abs(a-b) for a,b in zip(w,prev));fee=F(bp,10000)*turn
    nw*= (1-fee)*(1+gross);gw*=1+gross;pk=max(pk,nw);dd=min(dd,nw/pk-1);t+=turn;fees+=fee
    prev= [a*(1+b)/(1+gross) for a,b in zip(w,r)];steps+=1
   out[str(bp)]={'net_wealth':float(nw),'net_log':math.log(float(nw)),'gross_wealth':float(gw),'gross_log':math.log(float(gw)),'max_drawdown':float(dd),'gross_l1':float(t),'fee_rate_sum':float(fees),'periods':len(paths)}
  cache[bid]=out
 by={q['candidate_id']:q for q in z['results']}
 for cid,bid in behavior.items():
  assert by[cid]['behavioral_path_sha256']==bid
  for fee,metrics in cache[bid].items():
   for k,v in metrics.items():
    actual=by[cid]['metrics'][fee][k];maxerr=max(maxerr,abs(actual-v));assert math.isclose(actual,v,rel_tol=2e-10,abs_tol=2e-11);checks+=1
 assert len(cache)==z['unique_economic_paths']
 if phase=='development':
  metrics={i:round(cache[b][str(ctx['primary_fee_bp'])]['net_log'],12) for i,b in behavior.items()}
  pathcnt={arm['name']:len({behavior[i] for i in arm['candidate_ids']}) for arm in x['arms']}
  assert pathcnt==z['arm_behavioral_path_counts']==R['arm_behavioral_path_counts'];assert len(set(pathcnt.values()))>1 and z['behavioral_budget_equal'] is False
  picks=[]
  for arm,e in zip(x['arms'],z['lock']['selection_evidence']):
   winner=sorted(arm['candidate_ids'],key=lambda i:(-metrics[i],i))[0];picks.append(winner)
   assert e['winner_id']==winner and e['primary_net_log_12dp']==metrics[winner]
   assert {q['candidate_id']:q['primary_net_log_12dp'] for q in e['candidate_scores']}=={i:metrics[i] for i in arm['candidate_ids']}
  assert list(dict.fromkeys(picks+x['observation_policy']['reference_ids']))==z['lock']['observation_ids']
 print(phase,'structural',len(cs),'behavior paths',len(cache),'period steps',z['economic_period_steps'],'qualification',z['formal_qualification'],'evidence',z['independent_financial_evidence'])
print('Independent arithmetic',checks,'field values',steps,'unique monthly path steps',maxerr,'maxabs')
m=json.loads((P.parent/'source-map.json').read_bytes());pkg={n[4:]:v for n,v in m['new'].items() if n.startswith('src/df_fr_runtime/')}
wheel,=list((P/'dist').glob('df_fr_runtime*.whl'));z=zipfile.ZipFile(wheel);site=P/'venv/lib/python3.12/site-packages';rec,=[n for n in z.namelist() if n.endswith('.dist-info/RECORD')]; ins,=list(site.glob('df_fr_runtime-*.dist-info/RECORD'))
def verify(rows,read):
 n=0
 for name,d,s in rows:
  if not d:continue
  b=read(name);assert d=='sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('=') and int(s)==len(b);n+=1
 return n
assert H(wheel.read_bytes())==R['runtime_wheel_sha256']
print('wheel/install RECORD',verify(csv.reader(z.read(rec).decode().splitlines()),z.read),verify(csv.reader(ins.read_text().splitlines()),lambda f:(site/f).resolve().read_bytes()))
print('packages',len(pkg),sum(H(z.read(n))==v for n,v in pkg.items()),sum(H((site/n).read_bytes())==v for n,v in pkg.items()),sum(H((P.parent/'candidate'/('src/'+n)).read_bytes())==v for n,v in pkg.items()))
for n in ('numpy','deap'):
 meta,=list(site.glob(n+'-*.dist-info/METADATA'));print('physical',n,next(line for line in meta.read_text().splitlines() if line.startswith('Version: ')))
proj=json.loads((P/'projection.json').read_bytes());mix=json.loads((P/'mixed-pending-projection.json').read_bytes());print('Projection',len(proj['domains']),[(x['classification'],x['state'],x['qualification'],x['esa_granted']) for x in proj['research_task_details']]);print('mixed',mix['domains']['overview'][0]['value'],[(x['classification'],x['state']) for x in mix['research_task_details']])
