"""Exploratory transfer from archived negative labels, fresh synthetic populations."""
from run import *
g=np.random.default_rng(707431);N=8192
old=np.full((N,8),.005)
high=g.integers(0,8,N)
old[np.arange(N),high]=.18
# Audited outcomes for 24 historical proposals per family.
fail=g.binomial(24,1-old);rank=np.argsort(fail+g.random(fail.shape),axis=1)
# Paired independent within-family streams, indexed by family and draw number.
u=g.random((N,8,32));e=g.normal(size=(N,8,32));f=g.normal(size=(N,8,32))
out=[];raw=[];ii=np.arange(N)[:,None]
for w,p in [('stable',old),('rotated',np.roll(old,1,axis=1)),('flat',np.full_like(old,.026875))]:
    for method in ['uniform','soft','hard']:
        shares={'uniform':[4]*8,'soft':[10,10]+[2]*6,'hard':[32]+[0]*7}[method]
        fam=np.repeat(rank,shares,axis=1)
        seq=np.concatenate([np.arange(n) for n in shares]).astype(int)
        mu=np.where(u[ii,fam,seq]<p[ii,fam],1.5,-.1)
        pick=(mu+8/math.sqrt(96)*e[ii,fam,seq]).argmax(1)
        j=np.arange(N)
        y=mu[j,pick];accept=(4*y+f[j,fam[j,pick],seq[pick]])>quant(1)
        val=y*accept
        if method=='uniform':base=val
        delta=val-base;m=delta.mean();se=1.96*delta.std(ddof=1)/math.sqrt(N)
        raw.append((accept.astype('uint8')+2*(y>0)).astype('uint8'))
        out.append(dict(world=w,arm=method,value=val.mean(),delta=m,lo=m-se,hi=m+se))
write('failure',out);np.savez_compressed('failure_trials',codes=np.array(raw))
