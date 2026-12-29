import consumer as c,json,copy,hashlib
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal
e=[]
for i in range(12):
 t=120000+i*60000
 e.append({'session_id':'GEN-1-SEG-1','record_index':i+1,'received_mono_ns':100+i*100,'open_ms':t,'event_ms':t+60000,'open':str(Decimal(13+i%2)/Decimal('100000001')),'close':str(Decimal(17+(i*7)%13)/Decimal('100000001'))})
s=None;rs=[]
for x in e:
 r=c.advance(s,x);s=r['state'];rs.append(r['receipt'])
assert [len(x['reference_updates']) for x in rs]==[0]*7+[24]*5
assert sum(x['arithmetic_checks'] for x in rs)==720 and s['reference_intervals']==5 and len(s['window'])==6
# Independently reconstruct all target and economic paths without calling consumer/Faber.
def truth(a,f):
 if a[0]=='term':return a[2] if a[1]=='b' else Decimal(0) if a[2]=='0' else f[a[2]]
 v=[truth(x,f) for x in a[1:]]
 return v[0]>v[1] if a[0]=='gt' else v[0]<v[1] if a[0]=='lt' else v[0] and v[1]
n=0
for row in c.candidates():
 id=row['native_candidate_id']
 for fee in c.FEES:
  prev=[F(0),F(1)];wealth=F(1)
  for i in range(5,10):
   close=Decimal(e[i]['close']);f={'body':close-Decimal(e[i]['open']),'delta1':close-Decimal(e[i-1]['close']),'delta5':close-Decimal(e[i-5]['close'])}
   risk=F(1,4) if truth(row['ast'],f) else F(0)
   ret=F(Decimal(e[i+2]['close']))/F(Decimal(e[i+1]['close']))-1
   turn=abs(risk-prev[0])+abs(1-risk-prev[1]);gross=risk*ret;net=(1-F(fee)*turn)*(1+gross)-1
   drift=[risk*(1+ret)/(1+gross),(1-risk)/(1+gross)];wealth*=1+net;prev=drift
   item=next(x for x in rs[i+2]['reference_updates'] if x['candidate_id']==id and x['fee']==fee)
   assert item['target']==str(risk) and item['net']==str(net) and item['turn']==str(turn) and item['wealth']==str(wealth) and item['weights']==list(map(str,drift));n+=5
  assert s['book'][id][fee]=={'weights':list(map(str,prev)),'wealth':str(wealth),'updates':5};n+=1
for bad in ({**e[-1]}, {**e[-1],'record_index':13}, {**e[-1],'record_index':13,'open_ms':e[-1]['open_ms']+120000}, {**e[-1],'record_index':13,'session_id':'GEN-2-SEG-1'}):
 try:c.advance(s,bad)
 except ValueError:n+=1
 else:raise AssertionError
out={'status':'PASS_SYNTHETIC_INCREMENTAL_REFERENCE_ONLY','candidates':12,'fee_arms':2,'events':12,'reference_intervals':5,'arithmetic_checks':720,'independent_checks':n,'source_requests':0,'real_orders':0}
p=Path('consumer-controls.json')
with p.open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out))
