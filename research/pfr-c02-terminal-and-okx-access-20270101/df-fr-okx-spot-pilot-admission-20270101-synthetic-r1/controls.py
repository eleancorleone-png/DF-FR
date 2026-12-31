import sys,time,json,copy
from pathlib import Path
import gate as G
S=G.S
sys.addaudithook(lambda e,a: (_ for _ in ()).throw(RuntimeError('NETWORK_REFUSED')) if e.startswith('socket.') else None)
f=json.loads((Path(S.__file__).parent/'fixtures.json').read_text())
d=next(x['response'] for x in f['catalog'] if x['instType']=='SPOT')
t=f['time_response'];wall=int(t['data'][0]['ts'])*S.NS_PER_MS
mono=1_000_000_000; rtt=10*S.NS_PER_MS
scope={'purpose':'SYNTHETIC_PERSONAL_LOCAL_SOURCE_ONLY','region':'SYNTHETIC_REGION','transport':'FIXTURE_NO_NETWORK','directory_gets':1,'time_gets':1,'ws_connections':1,'retry':0,'data_export':False,'credentials':False}
def invoke(sc=scope,dd=d,tt=t,rt=rtt,rxw=wall,age=0,noww=None):
 return G.admit(sc,S.compact(dd),S.compact(tt),mono-rt,wall-rt,mono,rxw,mono+age,wall+age if noww is None else noww)
result=invoke()
assert result['status']=='SYNTHETIC_ONLY_ACTUAL_HOLD' and 0<len(result['cohort'])<=3 and result['deadline_mono']==mono+S.MAX_SESSION_NS
checks=3
def reject(fn):
 global checks
 try:fn()
 except ValueError:checks+=1
 else:raise AssertionError('accepted')
for key,bad in [('credentials',True),('data_export',True),('retry',1),('directory_gets',2),('time_gets',0),('ws_connections',2),('region','ACTUAL_UNKNOWN'),('transport','NETWORK')]:
 sc=dict(scope);sc[key]=bad;reject(lambda:invoke(sc=sc))
reject(lambda:invoke(rt=251*S.NS_PER_MS))
reject(lambda:invoke(rxw=wall+3*S.NS_PER_MS))
reject(lambda:invoke(age=120001*S.NS_PER_MS))
reject(lambda:invoke(noww=wall+3*S.NS_PER_MS))
for code in ['50011','403','1']:
 dd=copy.deepcopy(d);dd['code']=code;reject(lambda:invoke(dd=dd))
dd=copy.deepcopy(d);dd['data']+=dd['data'][:1];reject(lambda:invoke(dd=dd))
dd=copy.deepcopy(d);dd['data'][0]['instId']='ACTUAL-X';reject(lambda:invoke(dd=dd))
print('PASS',checks,'SYNTHETIC_ONLY')
