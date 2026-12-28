"""Reprice selected positions without reusing the table or score functions."""
import math
from run import *
def read(f):return list(csv.DictReader(open(f+'.csv')))
def near(a,b):assert abs(float(a)-float(b))<1.1e-7,(a,b)
means=read('means');follow=read('follow')
Z=[];fresh=np.load('newseeds.npz')['trace'].reshape(6,32,8,7,3)
for wi,w in enumerate(worlds):
    trace=np.load(w+'.npz')['trace']
    for start,raw,masks in [(100,trace,np.arange(512)),(300,fresh[wi],np.array([511,127,255,383,121,447,0]))]:
        pool,dec,audit=np.moveaxis(raw.astype(int),-1,0)
        assert ((np.unpackbits(raw[:,:,:,0,None],axis=-1).sum(-1)==5)&(np.unpackbits(raw[:,:,:,2,None],axis=-1).sum(-1)==2)).all()
        assert ((pool&audit)==audit).all()
        assert ((pool&(2**P[dec%32]).sum(-1))==(2**P[dec%32]).sum(-1)).all()
        assert not ((dec&64>0)&((masks&64)==0)).any()
        values=[];actual=[];loss=[];flip=[]
        for i in range(32):
            g=np.random.default_rng(1010000+1000*wi+start+i)
            for t in range(8):
                generate(g,w,t);generate(g,w,t)
                x,r,mu,c=generate(g,w,t)
                a=dec[i,t];J=P[a%32]
                q=x[(masks%2)[:,None],J].astype(float)/2
                gross=q.sum(1)
                u=np.diff(q,axis=-1,prepend=0,append=0)
                v=np.where((masks&8)[:,None],abs(u.sum(1)),abs(u).sum(1))
                cost=(c*v+.28*v**2).sum(1);yes=(a&32)>0
                values.append((gross@mu-cost)*yes);actual.append((gross@r-cost)*yes)
                loss.append(cost*yes);flip.append((-gross@mu-cost)*yes)
        if start==100:
            Z.append(np.array(values).reshape(32,8,512).mean(1))
            for k,ar in [('value',values),('net',actual),('cost',loss)]:
                assert np.allclose(np.mean(ar,0),[float(r[k]) for r in means if r['world']==w],atol=1e-7,rtol=0)
        else:
            for name,ar in [(w,values)]+([('late_flip',flip)] if wi==0 else []):
                assert np.allclose(np.mean(ar,0),[float(r['value']) for r in follow if r['world']==name],atol=1e-7,rtol=0)
def checks(row,d):
    a=d.mean();h=2.04*d.std(ddof=1)/math.sqrt(32)
    for k,y in zip(('mean','lo','hi'),(a,a-h,a+h)):near(row[k],y)
for row in read('effects'):
    v=np.mean(Z,0) if row['world']=='ALL' else Z[worlds.index(row['world'])]
    bits=[int(t)-1 for t in row['term'].split('x')]
    def avg(bitmask):return v[:,[all(((j>>i)&1)==((bitmask>>h)&1) for h,i in enumerate(bits)) for j in range(512)]].mean(1)
    checks(row,avg(1)-avg(0) if len(bits)==1 else avg(3)-avg(2)-avg(1)+avg(0))
for row in read('paired'):
    v=np.mean(Z,0) if row['world']=='ALL' else Z[worlds.index(row['world'])]
    h=row['term']
    ref=511-2**(int(h[4:])-1) if h.startswith('drop') else h[5:]
    checks(row,v[:,511]-(0 if ref=='cash' else v[:,int(ref)]))
print('PASS')
