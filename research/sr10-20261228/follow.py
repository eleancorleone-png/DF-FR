"""Post hoc, new seeds. Compare removal, confirmation, and mean-only reversal."""
import math
from run import *
focus=[511,127,255,383,121,447,0]
def pair(x):
    d=x.mean(-1);u=d.mean();e=2.04*d.std(ddof=1)/math.sqrt(len(d));return u,u-e,u+e
rows=[];raw=[]
for w in worlds:
    arr=[]
    for i in range(300,332):
        code,out=path(w,i)
        arr.append(out[:,focus])
        raw.append(code[:,focus])
    x=np.array(arr)
    if w=='aligned':
        alt=x.copy()
        alt[:,:, :,0]=-x[:,:,:,0]-2*x[:,:,:,4]
        # Fee unaffected by reversing only hidden conditional return mean after confirmation.
    for name,z in [(w,x)]+([('late_flip',alt)] if w=='aligned' else []):
        for j,m in enumerate(focus):
            a=z[:,:,j,0];u,l,h=pair(a-z[:,:,0,0])
            rows.append(dict(world=name,mask=m,value=a.mean(),vs_full=u,lo=l,hi=h))
    if w==worlds[0]:allx=[]
    allx.append(x)
for j,m in enumerate(focus):
    a=np.mean(allx,axis=0)[:,:,j,0];u,l,h=pair(a-np.mean(allx,axis=0)[:,:,0,0])
    rows.append(dict(world='ALL',mask=m,value=a.mean(),vs_full=u,lo=l,hi=h))
write('follow',rows)
np.savez_compressed('newseeds',trace=np.array(raw))
