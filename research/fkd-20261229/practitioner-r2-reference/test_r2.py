"""New targeted R2 delay, RSI, state, duration controls; no market source."""
import importlib.util,datetime as dt,json
from pathlib import Path
from decimal import Decimal
p=Path(__file__).with_name('r2.py');s=importlib.util.spec_from_file_location('r2_fixed',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
checks=0
def ok(z):
 global checks
 assert z;checks+=1
p={m.START:Decimal(100),m.START+m.DAY:Decimal(101),m.START+2*m.DAY:Decimal(100),m.START+3*m.DAY:Decimal(102),m.START+4*m.DAY:Decimal(102)}
r=m.indicators(p)
ok(r[m.START+2*m.DAY][0]==50);ok(r[m.START+3*m.DAY][0]==Decimal(100)*Decimal('1.25')/Decimal('1.5'));ok(r[m.START+4*m.DAY][0]==r[m.START+3*m.DAY][0])
ok(m.rsi(Decimal(0),Decimal(0))==50 and m.rsi(Decimal(1),Decimal(0))==100 and m.rsi(Decimal(0),Decimal(1))==0)
ds=m.days(m.START,dt.date(2018,1,15));p={d:Decimal(100)+Decimal(i)/100 for i,d in enumerate(ds)}
first=dt.date(2018,1,1);last=dt.date(2018,1,15)
# Deterministic mocked upstream signal sequence isolates strategy timing and trading duration from indicator math.
orig=m.indicators
base={d:(Decimal(80),True)for d in ds}
for k,v in [(-4,60),(-3,45),(-2,30),(-1,40),(0,70),(1,80)]:
 base[first+k*m.DAY]=(Decimal(v),True)
m.indicators=lambda _:base
rows,stats=m.targets(p,first,last)
ok(rows['R2'][0][2]==1 and rows['R2'][3][2]==0 and stats['R2']['holding_days']==3) # signal at first−2, exit signal first+1, exposure first..first+2
ok(stats['R2']['entries']==1 and stats['R2']['threshold_or_gate_exits']==1 and stats['R2']['forced_phase_exit']==0)
ok(stats['HOLD']['entries']==1 and stats['HOLD']['forced_phase_exit']==1 and stats['HOLD']['holding_days']==15 and sum(x[4] for x in rows['HOLD'])==2)
ok(stats['CASH']['entries']==0 and sum(x[4] for x in rows['CASH'])==0)
base[first-2*m.DAY]=(Decimal(30),False)
rows,stats=m.targets(p,first,last);ok(rows['R2'][0][2]==0 and rows['R2_NO_TREND'][0][2]==1)
m.indicators=orig
# Prefix invariance of actual indicators and targets up to d: modify p[d−1] and newer; target d still unchanged.
rows1,_=m.targets(p,first,last)
q=dict(p);q[first-m.DAY]*=Decimal(3);q[first]*=Decimal('0.3')
rows2,_=m.targets(q,first,last)
ok(all(rows1[k][0][2]==rows2[k][0][2] for k in m.ARMS))
print(json.dumps({'controls':checks,'raw_reads':0,'worker_runs':0,'score_runs':0}))

