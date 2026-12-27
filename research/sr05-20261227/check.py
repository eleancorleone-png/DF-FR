from run import *
from pathlib import Path
import hashlib, json
# Independent ordering definition for grouped and unrestricted Shapley
def orders(groups):
    blocks=[tuple(j for j in I if groups[j]==g) for g in sorted(set(groups))]
    for b in it.permutations(blocks):
        for internal in it.product(*(it.permutations(x) for x in b)):
            yield sum(internal,())
def oracle(groups):
    A=np.zeros((6,64));count=0
    for order in orders(groups):
        m=0;count+=1
        for j in order:
            A[j,m]-=1;m+=2**j;A[j,m]+=1
    return A/count
for groups in (tuple(I),(0,1,2,3,0,0),(0,1,2,0,1,2),(0,)*6):
    assert np.allclose(oracle(groups),weights(groups),atol=1e-12,rtol=0)
# Raw files may be split in archive. Restore in generator order.
def combine():
    return b''.join([Path('raw_'+w+'.csv').read_bytes().split(b'\n',int(j>0))[-1] for j,w in enumerate(worlds)])
if not Path('raw.csv').exists():Path('raw.csv').write_bytes(combine())
if Path('raw_stable.csv').exists():assert combine()==Path('raw.csv').read_bytes()
def read(name):
    with open(name+'.csv') as f:return list(csv.DictReader(f))
raw=read('raw');extra=read('scale_raw')
assert len(raw)==17280 and len(extra)==4608
for rs in [raw,extra]:
    assert len(set(tuple(list(r.values())[:5]) for r in rs))==len(rs)
    for r in rs:
        assert int(r['mask']).bit_count()==(0 if r['method']=='cash' else 3)
        if r['method'] in ['shapley','owen','book']:assert float(r['alloc_abs'])==0
        assert float(r['gap'])>=0 and float(r['cost'])>=0
def check(rs,table,lo):
    for r in read(table):
        a,b=r['pair'].split('-')
        v={j:[] for j in range(lo,lo+32)}
        for t in rs:
            j=int(t['rep'])
            if j in v and t['mode']==r['mode'] and r['world'] in ('ALL',t['world']) and t['method'] in (a,b):
                v[j].append(float(t['net'])*(1 if t['method']==a else -1))
        d=[2*math.fsum(l)/len(l) for l in v.values()]
        m=math.fsum(d)/32;e=2.04*math.sqrt(math.fsum((x-m)**2 for x in d)/(31*32))
        assert max(abs(float(r[key])-x) for key,x in zip(['delta','lo','hi'],[m,m-e,m+e]))<3e-6
check(raw,'contrasts',100);check(extra,'scale',200)
print('PASS: 4 ordering matrices, 21888 records, 112 paired summaries')
