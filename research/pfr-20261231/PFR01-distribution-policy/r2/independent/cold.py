import os,sys,json,gzip,hashlib,statistics,math,random,subprocess,shutil,copy,collections
from pathlib import Path
H=Path.home();R=H/'df-fr-pfr01-distribution-policy-20261231-r2';D=Path(__file__).resolve().parent;V=D/'fresh-replay'
checks=0
def ck(x):
 global checks
 assert x
 checks+=1
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(v):return hashlib.sha256(canon(v)).hexdigest()
def read(n):return json.loads(gzip.decompress((R/n).read_bytes()) if n.endswith('.gz') else (R/n).read_bytes())
def eq(x,y):return math.isclose(x,y,rel_tol=1e-10,abs_tol=2e-12)
ck(digest(R/'plan.json')=='f84aad8fd51502821f416b432e39dedbf88792cbf578fe5b7b63604c5de718b9')
ck(digest(R/'distribution_policy.py')=='8dc2c1e7f4cefb5a87a4284fbc240e321511fb231a4f64edb8fc69c33614fd89')
ck(digest(R/'_faber.py')=='77a0ca5cb7907df779dc5b89fef6d849c7af969ddb0171d44a89da98b8cf72f6')
SEALED='ba4eec84e44fec30538fe472b9752c92ff4e9f0966c71ff58d23903427eb4d8f'
ck(digest(R/'forecast-lock.json.gz')==SEALED)
p=read('plan.json');m=read('models.json');l=read('forecast-lock.json.gz');z=read('results.json')
identity={'plan_sha':digest(R/'plan.json'),'source_sha':digest(R/'distribution_policy.py'),'kernel_sha':digest(R/'_faber.py')}
ck(m['identity']==l['identity']==z['identity']==identity)
ck(m['dev_raw_sha']==digest(R/'dev-raw.json.gz') and l['model_sha']==digest(R/'models.json') and z['forecast_sha']==digest(R/'forecast-lock.json.gz') and z['settlement_sha']==digest(R/'settlement-raw.json.gz'))
sc={s['id']:s for s in p['scenes']};keyset={(s,i) for s in sc for i in range(p['paths'])}
def index(rows):
 d={(r['scene'],r['path']):r for r in rows};ck(len(d)==len(rows) and set(d)==keyset);return d
dev=index(read('dev-raw.json.gz'));models=index(m['models']);locks=index(l['paths']);sett=index(read('settlement-raw.json.gz'));reports=index(z['path_results'])
def rseed(seed,n,law):
 a=random.Random(seed);b=random.Random(seed+97);xs=[a.randrange(3) for _ in range(n)];ys=[b.choices(range(4),weights=law[x],k=1)[0] for x in xs];return xs,ys
def net(r,c):return (1-2*c)**2*(1+r)-1
def clocks(r,j):
 ck(r['index']==j and r['feature_available']==4*j and r['decision']==4*j+1 and r['label_available']==4*j+2)
for sid,i in sorted(keyset):
 scene=sc[sid];c=scene['fee_per_l1_bp']/1e4
 dx,dy=rseed(p['dev_seed_base']+i,p['dev_n'],scene['distribution']);dr=dev[sid,i];md=models[sid,i]['model'];lk=locks[sid,i];sr=sett[sid,i]
 ck(dr['seed']==p['dev_seed_base']+i and lk['seed']==p['validation_seed_base']+i and md['cut']==4*p['dev_n'] and md['dev_n']==p['dev_n'] and lk['model_hash']==dig(md))
 ct=[[0]*4 for _ in range(3)]
 ck(len(dr['rows'])==len(dx))
 for j,(row,x,y) in enumerate(zip(dr['rows'],dx,dy)):
  clocks(row,j);ck(row['context']==x and row['outcome']==y and row['label_available']<md['cut']);ct[x][y]+=1
 ck(md['counts']==ct)
 pool=[sum(k[j] for k in ct) for j in range(4)]
 cond=[[(v+1)/(sum(k)+4) for v in k] for k in ct];un=[(v+1)/(sum(pool)+4) for v in pool]
 ck(md['conditional']==cond and md['unconditional']==un)
 xval,yval=rseed(lk['seed'],p['validation_n'],scene['distribution'])
 ck(len(lk['rows'])==len(sr['rows'])==len(xval))
 means={a:[] for a in p['arms']};wealth={a:1. for a in p['arms']};peak=wealth.copy();dd={a:0. for a in p['arms']}
 for j,(f,t,x,y) in enumerate(zip(lk['rows'],sr['rows'],xval,yval),p['dev_n']):
  r=f['feature'];clocks(r,j);ck(r['context']==x and 'outcome' not in r and r['decision']>md['cut'])
  q=cond[x];up=q[2]+q[3];sg=[((1-up)*un[k]/sum(un[:2]) if k<2 else up*un[k]/sum(un[2:])) for k in range(4)]
  ck(eq(sum(sg[2:]),up))
  ps={'conditional_distribution':q,'conditional_sign_global_severity':sg,'unconditional':un}
  for a,v in ps.items():
   ck(all(eq(x,y) for x,y in zip(v,f['probabilities'][a])))
   ex=sum(x*net(y/1e4,c) for x,y in zip(v,p['support_bp']))
   ck(eq(ex,f['expected_net'][a]) and f['actions'][a]==int(ex>0))
  ck(f['actions']['cash']==0 and f['actions']['fixed_long']==1)
  ck(t['index']==j and t['outcome']==y and t['return_bp']==p['support_bp'][y] and t['label_available']==r['label_available'])
  for a,action in f['actions'].items():
   n=net(p['support_bp'][y]/1e4,c) if action else 0
   ck(eq(t['settled'][a]['net_bp'],n*1e4) and eq(t['settled'][a]['turnover_l1'],4*action));means[a].append(n*1e4);wealth[a]*=1+n;peak[a]=max(peak[a],wealth[a]);dd[a]=max(dd[a],1-wealth[a]/peak[a])
 for a,vs in means.items():
  rr=reports[sid,i]['result'][a];ck(eq(rr['mean_net_bp'],statistics.fmean(vs)) and eq(rr['terminal_wealth'],wealth[a]) and eq(rr['max_drawdown'],dd[a]))
for sid in sc:
 for a in p['arms']:
  vals=[reports[sid,i]['result'][a]['mean_net_bp'] for i in range(p['paths'])]
  ck(eq(z['aggregate'][sid][a]['mean_net_bp'],statistics.fmean(vals)) and eq(z['aggregate'][sid][a]['mean_path_net_mcse'],statistics.stdev(vals)/math.sqrt(p['paths'])))
 ck(eq(z['aggregate'][sid]['conditional_distribution']['sign_brier'],z['aggregate'][sid]['conditional_sign_global_severity']['sign_brier']))
ck(z['aggregate']['null']['conditional_distribution']['mean_net_bp']<0)
ck(z['aggregate']['adverse_cost']['conditional_distribution']['active']==0)
# Same sign P(up)=.7, different magnitudes produce opposite expected-net action.
qa=[.3,0,.7,0];qb=[0,.3,0,.7];c=.75/1e4
ck(sum(qa[2:])==sum(qb[2:]) and sum(q*net(k/1e4,c) for q,k in zip(qa,p['support_bp']))<0<sum(q*net(k/1e4,c) for q,k in zip(qb,p['support_bp'])))
# Fresh replay from only pinned source and plan, not copied outputs.
V.mkdir(mode=0o700,exist_ok=False)
for n in ('plan.json','distribution_policy.py','_faber.py','controls.py'):shutil.copyfile(R/n,V/n)
for phase in ('fit','lock'):subprocess.run([sys.executable,'-B',str(V/'distribution_policy.py'),phase],cwd=V,check=True,stdout=subprocess.DEVNULL)
ck(digest(V/'forecast-lock.json.gz')==SEALED)
subprocess.run([sys.executable,'-B',str(V/'distribution_policy.py'),'score',SEALED],cwd=V,check=True,stdout=subprocess.DEVNULL)
out=subprocess.check_output([sys.executable,'-B',str(V/'controls.py')],cwd=V)
(V/'technical.json').write_bytes(out)
files=('dev-raw.json.gz','models.json','forecast-lock.json.gz','settlement-raw.json.gz','results.json','technical.json')
for n in files:ck((R/n).read_bytes()==(V/n).read_bytes())
# Directed challenge in fresh replay imports only synthetic code.
sys.path.insert(0,str(V));import distribution_policy as A
model=models['asymmetric_signal',0]['model'];scene=sc['asymmetric_signal'];cost=scene['fee_per_l1_bp']/1e4
def deny(fun,msg):
 try:fun()
 except ValueError as e:ck(str(e)==msg)
 else:raise AssertionError(msg)
f=locks['asymmetric_signal',0]['rows'][0]['feature']
deny(lambda:A.forecast(model,{**f,'outcome':2},cost,p['support_bp']),'FUTURE_OUTCOME')
deny(lambda:A.forecast(model,{**f,'decision':f['decision']+1},cost,p['support_bp']),'CLOCK')
deny(lambda:A.fit([{**f,'outcome':1}],model['cut'],1),'LABEL_NOT_MATURE')
deny(lambda:A.score_path(p,scene,{**locks['asymmetric_signal',0],'model_hash':'changed'},model),'MODEL_LOCK')
# Exact previous coherent off-plan seed and new tuple/phase/pin attacks.
bad=copy.deepcopy(locks['asymmetric_signal',0]);bad['seed']=p['validation_seed_base']+100
xs=A.context_sequence(bad['seed'],p['validation_n'])
bad['rows']=[A.forecast(model,{**A.tick(j+p['dev_n']),'context':x},cost,p['support_bp']) for j,x in enumerate(xs)]
deny(lambda:A.score_path(p,scene,bad,model),'PLAN_SEED')
for key,val in (('path',True),('scene','null'),('path',12)):
 wrong=copy.deepcopy(locks['asymmetric_signal',0]);wrong[key]=val
 deny(lambda wrong=wrong:A.score_path(p,scene,wrong,model),'PLAN_SEED')
orig=l['paths'];modlist=m['models']
for rows in (orig[:-1],orig+[orig[0]]):
 deny(lambda rows=rows:A.check_keys(p,rows,p['validation_seed_base']),'PLAN_TUPLE_COUNT')
for rows in ([orig[0],orig[0]]+orig[2:], [orig[1],orig[0]]+orig[2:], [orig[0],{**orig[1],'scene':'null'}]+orig[2:]):
 deny(lambda rows=rows:A.check_keys(p,rows,p['validation_seed_base']),'PLAN_TUPLES')
deny(lambda:A.check_keys(p,[{**orig[0],'path':False}]+orig[1:],p['validation_seed_base']),'PLAN_TUPLE_TYPE')
deny(lambda:A.check_keys(p,[bad]+orig[1:],p['validation_seed_base']),'PLAN_SEED')
deny(lambda:A.check_keys(p,[modlist[0],modlist[0]]+modlist[2:]),'PLAN_TUPLES')
deny(lambda:A.score_cli(p,None),'EXPECTED_LOCK_PIN_REQUIRED')
deny(lambda:A.score_cli(p,'f'*64),'EXTERNAL_LOCK_MISMATCH')
# Independently compare R1 identities/results. Raw data are synthetic.
old=H/'df-fr-pfr01-distribution-policy-20261231'
oldresults=json.loads((old/'results.json').read_text())
ck(oldresults['aggregate']==z['aggregate'] and oldresults['path_results']==z['path_results'])
for n in ('dev-raw.json.gz','settlement-raw.json.gz'):ck((R/n).read_bytes()==(old/n).read_bytes())
oldmodels=json.loads((old/'models.json').read_text());oldlock=json.loads(gzip.decompress((old/'forecast-lock.json.gz').read_bytes()))
ck(oldmodels['models']==m['models'] and oldlock['paths']==l['paths'])
ck(z['prospective_inference']=='UNKNOWN' and z['lock_pin_status']=='CALLER_SUPPLIED_MATCH_NOT_AUTHORITY')
# Altered but rehashed lock in separate fixture still must fail exact planned identity.
T=D/'attacks';T.mkdir(mode=0o700,exist_ok=False)
for n in ('plan.json','distribution_policy.py','_faber.py','models.json','dev-raw.json.gz'):
 shutil.copyfile(R/n,T/n)
A.ROOT=T
dup=copy.deepcopy(l);dup['paths'][1]=copy.deepcopy(dup['paths'][0])
(T/'forecast-lock.json.gz').write_bytes(gzip.compress(canon(dup),mtime=0))
deny(lambda:A.score_cli(p,SEALED),'EXTERNAL_LOCK_MISMATCH')
deny(lambda:A.score_cli(p,digest(T/'forecast-lock.json.gz')),'PLAN_TUPLES')
ck(not (T/'settlement-raw.json.gz').exists() and not (T/'results.json').exists())
# Phase guard: cannot run score without externally passed hash; cannot repeat score
# over existing immutable artifacts; lock cannot proceed without model.
def cmdfails(root,*args):
 q=subprocess.run([sys.executable,'-B',str(root/'distribution_policy.py'),*args],cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 ck(q.returncode!=0)
cmdfails(T,'score')
E=D/'empty-phase';E.mkdir(mode=0o700,exist_ok=False)
for n in ('plan.json','distribution_policy.py','_faber.py'):shutil.copyfile(R/n,E/n)
cmdfails(E,'lock');cmdfails(E,'score',SEALED)
ck(not (E/'forecast-lock.json.gz').exists() and not (E/'results.json').exists())
before={n:digest(V/n) for n in files};cmdfails(V,'score',SEALED);ck(before=={n:digest(V/n) for n in files})
print(json.dumps({'status':'PASS_R2_ARCHIVED_SYNTHETIC_AND_DELTA','checks':checks,'independent_paths_per_scene':12,'validation_episodes_per_scene':5040,'byte_identical_replay_files':len(files),'off_plan_seed_rejected':True,'tuple_and_duplicate_rejected':True,'externally_prespecified_synthetic_lock_matches':True,'r1_economic_scores_exact_equal':True,'author_faber_hash_matches':True,'prospective_inference':'UNKNOWN','lock_pin_status':'CALLER_SUPPLIED_MATCH_NOT_AUTHORITY','market_requests':0,'real_data_reads':0,'financial_effectiveness':'NOT_RUN'},sort_keys=True))
