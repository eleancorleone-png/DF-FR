from pathlib import Path
exec(Path('study.py').read_text().split('logs=[];')[0])
ev=pd.read_csv('evaluations.csv')
jobs=pd.read_csv('jobs.csv')
metrics=pd.read_csv('metrics.csv')
old=pd.read_csv('../R10/metrics.csv')
a=metrics[metrics.arm=='Uniform'].merge(old[old.method=='Mimic'],on=['grammar','seed','market'],suffixes=('','_old'))
assert len(a)==96 and (a.path==a.path_old).all() and np.allclose(a.log,a.log_old,atol=1e-12,rtol=0)
assert len(ev)==2688 and ev.groupby(['grammar','seed','arm']).path.nunique().eq(24).all()
def replace_gain(student,teacher,r):
 base=net(student,r)[0]
 now=np.log1p(teacher*r-fee*abs(teacher-np.r_[0,student[:-1]]))
 later=np.log1p(student[1:]*r[1:]-fee*abs(student[1:]-teacher[:-1]))
 return now-base+np.r_[later-base[1:],0.]
checks=0
def verify(base,alt,r,expected):
 global checks
 z=net(base,r)[0].sum()
 for i in range(len(r)):
    q=base.copy();q[i]=alt[i]
    assert abs(net(q,r)[0].sum()-z-expected[i])<1e-11
    checks+=1
rows=[]
for g,seed in itertools.product(range(2),range(8)):
 first=pool[g,seed,'C'][:24]
 elite=sorted(first,key=lambda i:(values(W[g][i]),i),reverse=True)[:6]
 idx=jobs.query("grammar==@g and seed==@seed and arm=='Uniform'").winner.item()
 team=W[g,elite];w=team.mean(0);f=features(X,team)
 signed=fit(f,influence(w,R))
 direct=fit(f,replace_gain(W[2,idx],w,R))
 for k,T in paths.items():
    r,x,d=markets[k]
    team=T[g,elite];u=team.mean(0);student=T[2,idx];F=features(x,team)
    v=influence(u,r);gain=replace_gain(student,u,r)
    verify(u,np.full(len(u),.5),r,-v)
    verify(student,u,r,gain)
    for label,b in [('Gate',signed),('Direct',direct)]:
        mask=predict(F,b)>cutoff(predict(f,b))
        z=np.where(mask,u,student)
        delta=(net(z,r)[0]-net(student,r)[0]).mean()
        gross=(net(z,r,0)[0]-net(student,r,0)[0]).mean()
        singles=gain[mask].sum()/len(r)
        if label=='Gate':
            m=metrics.query("grammar==@g and seed==@seed and market==@k and arm=='Gate'")
            assert digest(z)==m.path.item()
        rows.append([g,seed,k,label,mask.mean(),share(v.clip(min=0),mask),share(gain.clip(min=0),mask),gross,delta-gross,delta,singles,delta-singles,*b])
save('replacement',rows,'grammar seed market method fraction positive_vs_half positive_vs_student gross cost_effect net sum_local interaction intercept '+' '.join('b'+str(i) for i in range(11)))
print('PASS',checks,'single-month replacements, 96 R10 paths, 2688 dev slots, 112 gate paths')
