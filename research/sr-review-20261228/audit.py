"""Read-only post hoc audit of three conditional netted policies. Python + NumPy."""
import sys,csv,itertools,hashlib
from pathlib import Path
import numpy as np
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'sr10-20261228'
for line in (root/'SHA256SUMS').read_text().splitlines():
    sha,name=line.split()
    if name.endswith('.npz') or name in ('population.csv','run.py'):
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==sha
sys.path.insert(0,str(root))
from run import generate,table
def recover(w,path,T,m):
    seed=1010100+200*extra+worlds.index(w)*1000+path
    g=np.random.default_rng(seed)
    rng=np.random.default_rng(seed+500000)
    count=np.zeros(8)
    resid=np.zeros(8)
    for t in range(8):
        d,c,_=[table(generate(g,w,t)) for _ in range(3)]
        rng.gumbel(size=8)
        r=rng.gumbel(size=28)
        rng.gumbel(size=8)
        pool,b,audit=map(int,T[path,t,m])
        ok=[k for k,(i,j) in enumerate(pairs) if pool>>i&1 and pool>>j&1]
        corr=resid/(count+4) if m==511 else np.zeros(8)
        sc=d[0][1]+corr
        slots=sorted(ok,key=lambda k:r[k]+sum(sc[list(pairs[k])])/44,reverse=True)[:4]
        def score(k):return d[1][1,1,k]+sum(corr[list(pairs[k])])/2
        k=max(slots,key=score)
        assert k==b%32 and (score(k)>0)==bool(b&64)
        assert bool(b&32)==(bool(b&64) and c[1][1,1,k]>0)
        if m==511:
            assert int(T[path,t,447,1])==k+32*bool(b&64)
        for i in range(8):
            if audit>>i&1:
                count[i]+=1
                resid[i]+=c[0][1,i]-d[0][1,i]
        yield slots
worlds='aligned mismatch rare drift cost null'.split()
pairs=list(itertools.combinations(range(8),2))
def values(w,h):
    s=[.82,.82,.5,.5,.18,.18,0,0]
    if w=='mismatch':s=s[::-1]
    if w=='drift' and h:s=[-.8,-.8,-.4,-.4,.2,.2,.85,.85]
    q=[.9,.1] if w=='rare' else [.5,.5]
    c=2.4 if w=='cost' else .55
    for i,j in pairs:
        gross=0 if w=='null' else 48*1.8*(q[i%2]*s[i]+q[j%2]*s[j])
        # unconditional net position law for independent bars
        if i%2!=j%2: law={-.5:.5,.5:.5}
        else:
            a=q[i%2]*(1+s[i]*s[j])/4
            law={-1:a,1:a,0:1-2*a}
        fee=lambda x:c*abs(x)+.28*x*x
        yield gross-2*sum(p*fee(x) for x,p in law.items())-47*sum(p*r*fee(x-y) for x,p in law.items() for y,r in law.items())
ref={(r['world'],int(r['half']),int(r['mask'])):r for r in csv.DictReader((root/'population.csv').open())}
rows=[]
for extra in (0,1):
 rows=[]
 for w in worlds:
    if extra:
        T=np.zeros((32,8,512,3),dtype=np.uint8)
        T[:,:,[511,127,255,383,121,447,0]]=np.load(root/'newseeds.npz')['trace'].reshape(6,32,8,7,3)[worlds.index(w)]
    else:T=np.load(root/(w+'.npz'))['trace']
    cache={(m,p):list(recover(w,p,T,m)) for m in (121,127,511) for p in range(32)}
    for h in range(2):
        v=list(values(w,h))
        best=max(0,max(v))
        for m in (121,127,511):
            start=len(rows)
            for path in range(32):
                slots=cache[m,path]
                for t in range(4*h,4*h+4):
                    pool,b,_=map(int,T[path,t,m])
                    pick=b%32
                    asked,used=bool(b&64),bool(b&32)
                    ok=[k for k,(i,j) in enumerate(pairs) if pool>>i&1 and pool>>j&1]
                    assert len(ok)==10 and pick in ok and (asked or not used)
                    top=max(0,max(v[k] for k in ok))
                    x=v[pick]
                    pre=x*asked
                    final=x*used
                    short=max(0,max(v[k] for k in slots[t]))
                    loss=[best-top,top-short,short-max(0,x),max(0,x)*(not asked),max(0,x)*(asked and not used),max(0,-final)]
                    assert min(loss)>=0 and abs(sum(loss)+final-best)<1e-9
                    rows.append([w,m,path,t,best,*loss,final,final-pre,int(asked),int(used)])
            if extra:continue
            a=ref[w,h,m]
            assert abs(np.mean([r[11] for r in rows[start:]])-float(a['expected']))<1e-6
            assert sum(r[-1] for r in rows[start:])==int(a['accepted'])
 fields='oracle pool shortlist ranking no_proposal missed_confirm accepted_loss final confirm_gain proposed used'.split()
 def avg(w,m):
     return np.array([r[4:] for r in rows if r[1]==m and w in ('ALL',r[0])]).mean(0)
 with open('replica.csv' if extra else 'loss.csv','w') as f:
     out=csv.writer(f,lineterminator='\n')
     out.writerow(['world','mask',*fields])
     for w in worlds+['ALL']:
         for m in (121,127,511):out.writerow([w,m,*avg(w,m).round(7)])
 print(len(rows),'decisions verified')
