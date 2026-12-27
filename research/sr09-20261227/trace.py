"""Separate scalar replay for path 0; no access to latent labels in decision."""
from run import *
out=[]
for world in worlds:
    p,y,z,_=panel(world)
    for name in ('rotate','alarm','pooled'):
        a=arms.index(name);data=np.load(world+'.npz')
        matured=[];alert=False;hits=0;utility=0
        for t in range(T):
            j=t-D;new=[]
            if j>=0:
                for k in [2*(j%4),2*(j%4)+1]:
                    value=int(z[j,0,k]);new.append(str(k)+'='+str(value))
                    if value>=0:matured.append((j,k,value))
            lr=np.ones((T,K,2))
            for b,k,value in matured:
                lr[:b+1,k]*=alt[k]/p0[k] if value else (1-alt[k])/(1-p0[k])
            e=lr.mean();alert=alert or e>=20
            q=p0.copy()
            for k in range(K):
                if name=='alarm' and not alert:continue
                pool=name=='pooled'
                vals=[u for b,h,u in matured if (h//4==k//4 if pool else h==k) and (name!='alarm' or b>j-24)]
                m=32 if pool else 8
                q[k]=(m*p0[k]+sum(vals))/(m+len(vals))
            pick=int(q.argmax()) if max(q)>.25 else -1
            if t>=48:
                hits+=int(pick==7)
                utility+=8*p[t,pick]-2 if pick>=0 else 0
            out.append(dict(world=world,path=0,arm=name,t=t,matured=' '.join(new),e=e,alert=int(alert),
                pick=pick,requests=str(2*(t%4))+' '+str(2*(t%4)+1),**{'p'+str(i):float(v) for i,v in enumerate(q)}))
        for key,v in [('pick7',hits/80),('expected',utility/80)]:
            assert abs(v-data['records'][a,0,list(data['fields']).index(key)])<1e-8
write('trace',out)
