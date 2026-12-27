from run import *
import statistics as st
def read(name):
    with open(name+'.csv') as f:return list(csv.DictReader(f))
rows=read('small');edges=read('edges')
assert len(rows)==1080 and len(edges)==216 and len(read('large'))==60
for r in read('contrasts'):
    d=[]
    for i in range(100,132):
        a=[t for t in rows if int(t['rep'])==i and r['world'] in (t['world'],'ALL')]
        means=[st.fmean(float(t[r['metric']]) for t in a if t['arm']==arm) for arm in ['hybrid','swap']]
        d.append(means[0]-means[1])
    m=st.fmean(d);e=2.04*st.stdev(d)/math.sqrt(32)
    assert max(abs(float(r[k])-v) for k,v in zip(['mean','lo','hi'],[m,m-e,m+e]))<1e-7
ties=[]
for r in read('integer_check'):
    assert r['pending']=='0' and r['optimal']=='1'
    dev,test,c,_=sample(10000,r['world'],int(r['rep']))
    for s in r['winners'].split('|'):
        I=list(map(int,s.split('-')))
        vals=[]
        for data in (dev,test):
            q=data[2][I].sum(0)/10
            vals.append(sum(q*data[3])-sum(c*abs(v)+.45*v*v for v in np.diff(q,prepend=0,append=0)))
        assert abs(vals[0]-int(r['units'])/1e9)<1e-6
        ties.append(dict(world=r['world'],rep=r['rep'],ids=s,dev=vals[0],test=vals[1]))
write('ties',ties)
print('pass',len(ties))
