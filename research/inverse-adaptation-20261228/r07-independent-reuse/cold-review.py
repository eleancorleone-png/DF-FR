import zipfile,hashlib,json,io,collections,math,sys
import numpy as np
from scipy.stats import t
p=sys.argv[1]; b=open(p,'rb').read(); assert hashlib.sha256(b).hexdigest()=='65b4a283a3c5959ad870c44083848e2ef2a92d3186f36a679e225aa8055013e7'
z=zipfile.ZipFile(io.BytesIO(b)); assert z.testzip() is None
R=json.loads(z.read('rows.json')); T=json.loads(z.read('traces.json')); S=json.loads(z.read('summary.json'))
a=np.load(io.BytesIO(z.read('raw.npz')),allow_pickle=False); X,Q,Z,Y,PAIR,K=[a[k] for k in ('x','q','z','y','pair','proxy')]
worlds=['visible','wrong','hidden','null','stable']; arms=['static','learned','fixed']; groups=collections.defaultdict(list); checks=collections.Counter(); budget=collections.defaultdict(list); proxy_rates=collections.defaultdict(list); truth=collections.defaultdict(collections.Counter); maxerr=0
def ck(key,v):
 checks[key]+=1
 assert v,key
def close(key,u,v):
 global maxerr
 e=abs(u-v);maxerr=max(maxerr,e); ck(key, e<1e-10)
def selected_pnl(i,arm,c,l,h):
 (u,v),s,j=c
 pos=s*X[i,l:h,u]*X[i,l:h,v]
 if arm!='static':pos=pos*Q[i,l:h,j if arm=='learned' else 0]
 return pos*Y[i,l:h]-.0001*np.abs(np.diff(pos,prepend=0))
ck('coverage',len(R)==len(T)==1500 and X.shape==(500,2400,6) and Q.shape==(500,2400,4))
for s in range(100):
 base=s*5; pool0=T[base*3]['pool']; k=int(K[base]); pair=tuple(PAIR[base])
 for w,world in enumerate(worlds):
  i=base+w
  ck('common_raw',np.array_equal(X[i],X[base]) and np.array_equal(Z[i],Z[base]) and np.array_equal(PAIR[i],PAIR[base]) and K[i]==k)
  sig=.003*X[i,:,pair[0]]*X[i,:,pair[1]]*(1 if world=='stable' else Z[i]) if world!='null' else 0
  ck('common_residual',np.allclose(Y[i]-sig,Y[base+3],atol=1e-15,rtol=0))
  proxy_rates[world].append([float(np.mean(Q[i,l:h,k]==Z[i,l:h])) for l,h in ((0,800),(800,1600),(1600,2400))])
  for j,arm in enumerate(arms):
   m=3*i+j; r,tr=R[m],T[m]; key=(7000+s,world,arm)
   ck('identity',tuple(r[x] for x in ('seed','world','arm'))==key==tuple(tr[x] for x in ('seed','world','arm')))
   ck('shared_pool',tr['pool']==pool0 and len(tr['scores'])==len(pool0)==48)
   ck('finite_scores',all(math.isfinite(v) for v in tr['scores']))
   ck('argmax',tr['idx']==max(range(48),key=lambda c:tr['scores'][c]))
   eff={(tuple(p),sg,h if arm=='learned' else 0) for p,sg,h in pool0}; budget[arm].append(len(eff))
   # Recorded-score consistency for duplicate effective candidates, not a rescore of all 48.
   dup={}
   for (p,sg,h),v in zip(pool0,tr['scores']):
    ident=(tuple(p),sg,h if arm=='learned' else 0)
    if ident in dup:close('duplicate_score',v,dup[ident])
    dup[ident]=v
   c=pool0[tr['idx']]
   ck('pair',r['pair_correct']==(tuple(c[0])==pair))
   ck('proxy',r['proxy_correct']==(c[2]==k if arm=='learned' else None))
   close('selected_dev',float(selected_pnl(i,arm,c,0,800).mean()),tr['scores'][tr['idx']])
   v=selected_pnl(i,arm,c,800,1600); blocks=v.reshape(40,20).mean(1); stat=float(blocks.mean()/(blocks.std(ddof=1)/np.sqrt(40)))
   close('confirm',float(v.mean()),tr['confirm']);close('t',stat,tr['stat'])
   ck('accept',r['accept']==(stat>t.ppf(1-.05/3,39)))
   close('test',float(selected_pnl(i,arm,c,1600,2400).mean()*1e4) if r['accept'] else 0.,r['test'])
   groups[(world,arm)].append(r)
   tt=truth[(world,arm)]; tt['pair_correct']+=r['pair_correct'];tt['pair_and_sign_correct']+=r['pair_correct'] and c[1]==1
   tt['pair_and_proxy_and_sign']+=r['pair_correct'] and c[1]==1 and (c[2]==k if arm=='learned' else (k==0 if arm=='fixed' else True))
   tt['accepted_pair_correct']+=r['accept'] and r['pair_correct'];tt['accepted']+=r['accept']
ix=np.random.default_rng(123).integers(100,size=(10000,100))
for w in worlds:
 base=np.array([r['test'] for r in groups[w,'static']]);
 for arm in arms:
  rows=groups[w,arm]; y=np.array([r['test'] for r in rows]); d=y-base; result=[sum(r['accept'] for r in rows),sum(r['pair_correct'] for r in rows),float(y.mean()),float(d.mean()),*np.quantile(d[ix].mean(1),[.025,.975])]; ref=S[w][arm]
  for u,v in zip(result,[*ref[:4],*ref[4]]):close('summary',u,v)
print(json.dumps({'checks':checks,'total':sum(checks.values()),'maxerr':maxerr,'effective_budget':{a:[min(v),float(np.mean(v)),max(v)] for a,v in budget.items()},'proxy_agreement':{w:np.mean(v,axis=0).tolist() for w,v in proxy_rates.items()},'truth':{w+'/'+a:t for (w,a),t in truth.items()},'source_members':{n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}},sort_keys=True))
