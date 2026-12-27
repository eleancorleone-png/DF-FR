"""X06a pure synthetic, research-only. Restricted FR015-compatible AST subset.
No exchange/data/network/ESA. Integer +/-2 features, allowlisted operations only.
"""
import argparse,hashlib,itertools,json,math,random,time,resource
from pathlib import Path
import numpy as np
N,T,B,K=32,360,240,3
ROOT=2026122706; COST=1; EDGE=4; NOISE=8
ARMS=[('random','topK'),('random','niche'),('perturb','topK'),('perturb','niche')]
PRIM={'add':('n',('n','n')),'sub':('n',('n','n')),'abs':('n',('n',)),'gt':('b',('n','n')),'lt':('b',('n','n')),'and':('b',('b','b')),'or':('b',('b','b')),'not':('b',('b',))}
TERM={'n':['body','delta1','delta5','0','1','-1'],'b':[False,True]}
FEATURES=['body','delta1','delta5']
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def need(q,m):
 if not q: raise ValueError(m)
def validate(x,t='b',d=0):
 need(isinstance(x,list) and x and d<=4,'DEPTH')
 if x[0]=='term':
  need(len(x)==3 and x[1]==t and ((t=='b' and type(x[2]) is bool) or (t=='n' and type(x[2]) is str and x[2] in TERM[t])),'TERM');return 1
 need(x[0] in PRIM,'OP');ret,args=PRIM[x[0]];need(t==ret and len(x)==len(args)+1,'TYPE');n=1+sum(validate(y,z,d+1) for y,z in zip(x[1:],args));need(n<=31,'SIZE');return n
def interpret(x,features):
 if x[0]=='term':
  if x[1]=='b':return np.full(len(features),x[2],dtype=bool)
  return features[:,FEATURES.index(x[2])] if x[2] in FEATURES else np.full(len(features),int(x[2]),dtype=np.int64)
 a=[interpret(v,features) for v in x[1:]];op=x[0]
 f={'add':np.add,'sub':np.subtract,'abs':np.abs,'gt':np.greater,'lt':np.less,'and':np.logical_and,'or':np.logical_or,'not':np.logical_not}[op]
 return f(*a)
def generate(r,t='b',depth=4):
 if depth==0 or r.random()<.28:return ['term',t,r.choice(TERM[t])]
 name=r.choice([p for p,(q,_) in PRIM.items() if q==t]);return [name,*[generate(r,z,depth-1) for z in PRIM[name][1]]]
def nodes(x,t='b',p=()):
 yield p,t
 if x[0]!='term':
  for j,(y,z) in enumerate(zip(x[1:],PRIM[x[0]][1]),1):yield from nodes(y,z,p+(j,))
def replace(x,p,y):
 if not p:return y
 out=list(x);out[p[0]]=replace(out[p[0]],p[1:],y);return out
def perturb(x,r):
 p,t=r.choice(list(nodes(x)));return replace(x,p,generate(r,t,4-len(p)))
def world(seed,edge,shift=False):
 r=np.random.default_rng(seed);x=r.integers(-2,3,(T,3));z=np.empty(T,dtype=int);z[0]=r.integers(3)
 for t in range(1,T):z[t]=(z[t-1]+r.integers(1,3))%3 if r.random()<.1 else z[t-1]
 o=np.where(r.random(T)<.15,(z+1)%3,z);m=np.column_stack([x[:,0]>0,(x[:,1]>0)&(x[:,2]<0),np.abs(x[:,2])>1]);idx=(z+int(shift))%3;y=(edge*(2*m[np.arange(T),idx].astype(int)-1)+r.normal(0,NOISE,T));return x,o,y
# Only development arrays are passed to search, not hidden state/oracle/test.
def scores(a,y):
 a=np.asarray(a,dtype=int);cost=np.abs(np.diff(np.r_[0,a,0])).astype(float);r=a*y-COST*cost[:-1];r[-1]-=COST*cost[-1];return r
GRID=np.array(list(itertools.product(range(-2,3),repeat=3)),dtype=np.int64)
ORACLE=[GRID[:,0]>0,(GRID[:,1]>0)&(GRID[:,2]<0),np.abs(GRID[:,2])>1]
def fid(a):return hashlib.sha256(np.asarray(a,dtype=np.uint8).tobytes()).hexdigest()
def retained(pool,retention):
 order=sorted(pool.values(),key=lambda c:(-c['score'],c['id']))
 if retention=='topK':return order[:K]
 bins={}
 for c in order:
  bins.setdefault(c['bin'],c)
 return [bins[k] for k in sorted(bins)]
def search(d,seed,generation,retention):
 x,o,y=d;pool={};trace=[]
 for i in range(B):
  r=random.Random(int(seed)+i*100003);parents=retained(pool,retention);parent=None
  if generation=='perturb' and i>=30 and parents:
   parent=parents[r.randrange(len(parents))];ast=perturb(parent['ast'],r)
  else:ast=generate(r)
  row={'attempt':i,'parent':None if parent is None else parent['id'],'ast':ast}
  try:
   validate(ast);cid=digest(ast);a=interpret(ast,x);need(a.shape==(T,) and a.dtype==bool,'SIGNAL_TYPE');bh=fid(a);s=scores(a,y)
   c={'id':cid,'ast':ast,'behavior':bh,'score':float(s.mean()),'bin':min(2,int(a.mean()*3)),'conditional':[float(s[o==k].mean()) if np.any(o==k) else None for k in range(3)]}
   row.update(id=cid,behavior=bh,score=c['score'],bin=c['bin'])
   if bh in pool:row['status']='DUPLICATE_DEV_BEHAVIOR'
   else:pool[bh]=c;row['status']='ACCEPTED'
  except (ValueError,TypeError,IndexError,ArithmeticError) as ex:row.update(status='REJECTED',reason=str(ex))
  trace.append(row)
 return retained(pool,retention),trace,len(pool)
def deploy(keepers,d,dynamic):
 x,o,y=d;choices=[None,*keepers]
 if not dynamic:
  best=max(range(len(choices)),key=lambda j:0. if choices[j] is None else choices[j]['score'])
  a=np.zeros(T,dtype=int) if best==0 else interpret(choices[best]['ast'],x).astype(int)
 else:
  sel=[max(range(len(choices)),key=lambda j:0. if choices[j] is None else (-math.inf if choices[j]['conditional'][k] is None else choices[j]['conditional'][k])) for k in range(3)]
  aa=[np.zeros(T,dtype=int),*[interpret(c['ast'],x).astype(int) for c in keepers]];a=np.stack(aa)[np.array(sel)[o],np.arange(T)]
 return float(scores(a,y).mean()),fid(a)
def evaluate(keepers,test,shift):
 bits=[interpret(c['ast'],GRID) for c in keepers];recovered=sum(any(np.array_equal(a,b) for a in bits) for b in ORACLE)
 return {'recovered':recovered,'truth_behavior_count':len(set(fid(a) for a in bits)),'retained':len(keepers),'static':deploy(keepers,test,False)[0],'dynamic':deploy(keepers,test,True)[0],'shift_static':deploy(keepers,shift,False)[0],'shift_dynamic':deploy(keepers,shift,True)[0]}
def paired(v):
 v=np.asarray(v,float);m=float(v.mean());se=float(v.std(ddof=1)/np.sqrt(len(v)));q=2.3555682821599135 # t(df=31,.9875); Bonferroni for two co-primary contrasts, approximate
 return {'mean':m,'ci97_5_paired_t':[m-q*se,m+q*se],'n':len(v)}
def compute():
 start=time.perf_counter();allrows=[];seeds=np.random.SeedSequence(ROOT).spawn(N*2)
 for wi,(name,edge) in enumerate([('NULL',0),('EDGE',EDGE)]):
  for j in range(N):
   sub=seeds[wi*N+j].spawn(4);dev=world(sub[0],edge);test=world(sub[1],edge);shift=world(sub[2],edge,True);seed=int(sub[3].generate_state(1)[0]);rows={}
   for gen,ret in ARMS:
    b=time.perf_counter();keepers,trace,unique=search(dev,seed,gen,ret);res=evaluate(keepers,test,shift);res.update(unique_dev_behaviors=unique,valid_evaluations=sum(x['status']!='REJECTED' for x in trace),attempts=len(trace),seconds=time.perf_counter()-b,keepers=keepers,attempt_trace=trace);rows[f'{gen}:{ret}']=res
   a,b=rows['random:topK']['attempt_trace'],rows['random:niche']['attempt_trace'];need([x['ast'] for x in a]==[x['ast'] for x in b],'RANDOM_STREAM')
   allrows.append({'world':name,'replica':j,'arms':rows})
 obs=[r['arms'] for r in allrows if r['world']=='EDGE'];null=[r['arms'] for r in allrows if r['world']=='NULL']
 def effect(data,key):return [((r['random:niche'][key]-r['random:topK'][key])+(r['perturb:niche'][key]-r['perturb:topK'][key]))/2 for r in data]
 rec=paired(effect(obs,'recovered'));util=paired(effect(obs,'static'))
 summary={'edge_retention_recovery_effect':rec,'edge_retention_static_utility_effect':util,'supports_joint_increment':rec['ci97_5_paired_t'][0]>.25 and util['ci97_5_paired_t'][0]>.2,'null_retention_static_utility_effect':paired(effect(null,'static')),'edge_dynamic_secondary':{f'{g}:{r}':paired([a[f'{g}:{r}']['dynamic']-a[f'{g}:{r}']['static'] for a in obs]) for g,r in ARMS},'edge_perturb_recovery_effect':paired([((r['perturb:topK']['recovered']-r['random:topK']['recovered'])+(r['perturb:niche']['recovered']-r['random:niche']['recovered']))/2 for r in obs]),'edge_factor_interaction_recovered':paired([(r['perturb:niche']['recovered']-r['perturb:topK']['recovered'])-(r['random:niche']['recovered']-r['random:topK']['recovered']) for r in obs])}
 return {'status':'SCOPED_SYNTHETIC_X06A','summary':summary,'replicas':allrows,'real_market_data':False,'real_orders':0,'esa_granted':False,'no_frozen_oos_read':True,'seconds':time.perf_counter()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
def main():
 p=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');p.add_argument('--freeze',type=Path);p.add_argument('--freeze-sha256');p.add_argument('--output',type=Path);a=p.parse_args()
 if not a.execute:
  print(json.dumps({'status':'STRUCTURE_ONLY_NO_EXPERIMENT_RUN','numpy_version':np.__version__,'arms':len(ARMS)}));return
 if a.freeze is None or a.freeze_sha256 is None or a.output is None:raise SystemExit('EXPLICIT_FIXED_PROTOCOL_AND_OUTPUT_REQUIRED')
 raw=a.freeze.read_bytes();need(hashlib.sha256(raw).hexdigest()==a.freeze_sha256,'FREEZE_PIN')
 protocol=json.loads(raw);need(hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==protocol['code_sha256'],'CODE_PIN')
 need(protocol['scope']=='PURE_SYNTHETIC_NOT_STAGE_A' and protocol['numpy_version']==np.__version__ and protocol['seed']==ROOT and protocol['replicas_per_world']==N and protocol['attempts_per_arm']==B,'PROTOCOL_SCOPE')
 with a.output.open('x',encoding='utf-8') as f:
  result=compute();result['freeze_sha256']=a.freeze_sha256;result['code_sha256']=protocol['code_sha256']
  json.dump(result,f,ensure_ascii=False,sort_keys=True,allow_nan=False);f.write('\n')
 print(json.dumps({'status':result['status'],'replica_worlds':len(result['replicas']),'no_real_orders':True,'output_sha256':hashlib.sha256(a.output.read_bytes()).hexdigest()}))
if __name__=='__main__':main()
