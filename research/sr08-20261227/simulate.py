from model import *
import numpy as np,time
worlds='calibrated reverse scarce weak badcal badverify flip'.split()
B=12
@cache
def step(s,b,method):
    return policy(s,b,B,method),stop(s)
def panel(w,batch):
    g=np.random.default_rng(808000+worlds.index(w)*1000+batch)
    N=256
    H=g.random(N)<(.2 if w=='reverse' else .8)
    Y=g.random((N,B))<(.025 if w=='scarce' else .15)
    pos=.55 if w=='weak' else .85
    G=Y==(g.random((N,B))<np.where(H[:,None],pos,1-pos))
    V=Y==(g.random((N,B))<(.55 if w=='badverify' else .9))
    C=H==(g.random(N)<(.1 if w=='badcal' else .9))
    return G.astype(int).tolist(),V.astype(int).tolist(),C.astype(int).tolist(),(Y if w!='flip' else ~Y).astype(int).tolist(),g.random((N,B)).tolist()
def run(G,V,C,Y,R,method):
    s=root;b=B;labels=[];neg=changed=cross=0
    while True:
        choices,(val,j)=step(s,b,method)
        a=choices[int(len(choices)*R[B-b])] if len(choices)>1 else choices[0]
        before=labels.index(j) if j>=0 else -1
        if a=='S':break
        if a=='G':
            x=G[len(labels)];labels.append(x)
        elif a=='C':x=C
        else:
            target=labels.index(int(a[1]));x=V[target];labels[target]=2+2*int(a[1])+x
        b-=cost[a];s=update(s,a,x)
        if a.startswith('V') and x==0:
            neg+=1;who=stop(s)[1];after=labels.index(who) if who>=0 else -1
            changed+=before!=after
            cross+=before!=after and before!=target and after!=target
    outcome=0 if before<0 else (1 if Y[before] else -1)
    return len(labels),sum(t>=2 for t in labels),int(s[6]!=-1),neg,changed,cross,before,outcome,val
def main():
    raw=np.zeros((7,32,256,8,9),dtype='float32');perf=[]
    for wi,w in enumerate(worlds):
        for batch in range(32):
            data=list(zip(*panel(w,batch)))
            for a,method in enumerate(arms):
                t=time.perf_counter()
                raw[wi,batch,:,a]=[run(*r,method) for r in data]
                perf.append(dict(world=w,batch=batch,arm=method,ms=(time.perf_counter()-t)*1000))
    np.savez_compressed('records',counts=raw[...,:8].astype('int8'),posterior=raw[...,8])
    write('timing',perf)
    g,v,c,neg,ch,cr,j,y,p=np.moveaxis(raw.astype(float),-1,0)
    used=g+2*v+c;assert used.max()<=B
    win=y==1;bad=y==-1;reject=y==0
    util=win*6-bad*2-price*used
    fields=dict(utility=util,estimated=p-price*used,spent=used,G=g,V=v,C=c,win=win,bad=bad,reject=reject,
                early=used<B,negative=neg,change=ch,other=cr)
    summary=[];comparisons=[]
    for wi,w in enumerate(worlds):
        for a,method in enumerate(arms):
            summary.append(dict(world=w,arm=method,**{k:float(x[wi,:,:,a].mean()) for k,x in fields.items()}))
        for h in ('fixed','two','noC','greedy','info'):
            d=(util[wi,:,:,0]-util[wi,:,:,arms.index(h)]).mean(1)
            m=d.mean();e=2.04*d.std(ddof=1)/math.sqrt(32)
            comparisons.append(dict(world=w,ref=h,delta=m,lo=m-e,hi=m+e))
    write('summary',summary);write('contrasts',comparisons)
if __name__=='__main__':main()
