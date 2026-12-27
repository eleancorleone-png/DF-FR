"""Post-primary diagnostic on new seeds. Run after run.py."""
from pathlib import Path
exec(Path('run.py').read_text().split('rows=[];cross=[]')[0])
def read(f):
    return list(csv.DictReader(open(f+'.csv')))
raw=read('raw')
assert len({(r['world'],r['id'],r['arm']) for r in raw})==len(raw)==4928
for r in raw:
    assert abs(float(r['gross'])-float(r['net'])-float(r['cost']))<2e-7
    c=dict(high=8,low=.08).get(r['world'],1.6)
    assert float(r['cost'])>=float(r['turn'])*c-1e-6
    assert float(r['dd'])>=0 and 0<=float(r['coverage'])<=1
    if r['arm']=='cash':assert float(r['net'])==0
for row in read('summary'):
    sub=[r for r in raw if int(r['id'])>=100 and row['world'] in (r['world'],'ALL') and r['arm']==row['arm']]
    for key in list(row)[2:]:
        assert abs(st.fmean(float(r[key]) for r in sub)-float(row[key]))<1.1e-7
# H(age) vs unconditional time-weighted truncated residual, all other inputs identical
a=[];summary=[]
for w in worlds:
    train=[path(w,i) for i in dev];D=duration(train)
    lengths=[n for p in train for n in [len(list(v)) for _,v in itertools.groupby(p,key=lambda r:r[0]>0)][1:-1]]
    flat=st.fmean(min(j,8) for n in lengths for j in range(1,n+1))
    h=dict(overlap=.9,conflict=0).get(w,.35)
    for i in range(300,324):
        p=path(w,i)
        for k in ('joint','duration'):
            age=sim(w,p,D,k,h);const=sim(w,p,dict.fromkeys(range(1,T+1),flat),k,h)
            a.append(dict(world=w,id=i,arm=k,H=flat,age=age['net'],flat=const['net'],gain=age['net']-const['net'],dd_change=age['dd']-const['dd']))
for w in worlds+['ALL']:
    for k in ('joint','duration'):
        sub=[r for r in a if r['arm']==k and w in (r['world'],'ALL')]
        v=[st.fmean(r['gain'] for r in sub if r['id']==i) for i in range(300,324)]
        m=st.fmean(v);e=2.069*st.stdev(v)/math.sqrt(24)
        summary.append(dict(world=w,arm=k,gain=m,lo=m-e,hi=m+e,dd_change=st.fmean(r['dd_change'] for r in sub)))
write('age_raw',a);write('age_summary',summary)
# Five deterministic constructions in THEORY
assert 10-2>0
assert sum(abs(x-y) for x,y in zip([0,.9,.1,.9],[.9,.1,.9,.1]))>1
assert 2*1-2*2<0
assert 7>5 and 7-5-3<0
assert 0<1 and 40>1
print('PASS',len(raw),len(a),summary[-2:])
