import copy,sys
import authority as A
sys.addaudithook(lambda e,a: (_ for _ in ()).throw(RuntimeError('NETWORK_FORBIDDEN')) if e.startswith('socket.') else None)
T=10**9;prior=100*T;cut=3200*T
z=[{'shard':i,'symbols':['SYN%d%02dUSDT'%(i,j) for j in range(30)]} for i in range(2)]
for i,k in enumerate(z):k['url']='fixture://'+str(i)+'/'+','.join(k['symbols'])
plan={'schema':'SYNTHETIC_DUAL_PRELOCK_PROJECTION','boot':'fixtureboot','shards':z,'lease_deadline':6000*T,'observed_cut':101*T}
auth={'schema':'SYNTHETIC_ROOT_AUTH_PROJECTION','scope':A.SCOPE,'shared_prelock_sha':A.digest(plan),'shards':2,'connections_reserved':2,'retries':0,'duration_seconds':5400}
parent={'pid':100,'start_ticks':1}
pair={'schema':'PFR_DUAL30_PAIR_ATTEMPT_V2','scope':A.SCOPE,'shared_prelock_sha':A.digest(plan),'pair_auth_sha':A.digest(auth),'boot':plan['boot'],'parent':parent,'started_mono_ns':102*T,'connections_reserved':2,'retries':0}
live={'boot':plan['boot'],'parent':parent,'pair_active':True,'pair_terminal':False,'children':[]}
for i,k in enumerate(z):
 child={'pid':101+i,'start_ticks':2+i};bind={'schema':'PFR_DUAL30_SHARD_BINDING_V1','scope':A.SCOPE,'shared_prelock_sha':A.digest(plan),'shard':k,'proof':'SYNTHETIC_PROOF_PROJECTION'}
 ticket={'schema':'PFR_DUAL30_CHILD_LAUNCH_V2','scope':A.SCOPE,'pair_attempt_sha':A.digest(pair),'binding_sha':A.digest(bind),'shard':i,'fds':list(range(10,40)),'gate_fd':42,'parent':parent}
 go={'schema':'PFR_DUAL30_CHILD_GO_V2','launch_ticket_sha':A.digest(ticket),'child':child}
 c={'binding':bind,'ticket':ticket,'go':go,'start':{'schema':'PFR_DUAL30_WORKER_START_V2','launch_go_sha':A.digest(go),'child':child,'boot':plan['boot']},'active':True,'terminal':False,'parent':parent,'child':child,'lanes':[]}
 for j,q in enumerate(k['symbols']):
  c['lanes'].append({'source':k['url']+'#lane='+q,'symbol':q,'fd':ticket['fds'][j],'fence_owner':parent,'fence_held':True,'writer_active':True,'boot':plan['boot'],'state':'ACTIVE','generation':1,'segment':1,'connected':103*T,'witnesses':50,'contiguous':True,'first_warmup_receive':200*T,'last_witness':3199*T,'capacity':512,'inode':[1,1000+i*30+j]})
 live['children'].append(c)
initial=A.admit(plan,pair,auth,A.SELECTION,live,cut,prior)
assert len(initial['workers'])==3
checks=1
def reject(fn):
 global checks
 try:fn()
 except ValueError:checks+=1
 else:raise AssertionError('accepted')
for field,bad in [('source','wrong'),('symbol','wrong'),('fd',99),('fence_held',False),('writer_active',False),('boot','old'),('state','CLOSED'),('generation',0),('segment',0),('connected',prior),('witnesses',49),('contiguous',False),('first_warmup_receive',prior),('last_witness',cut),('capacity',50)]:
 x=copy.deepcopy(live);x['children'][0]['lanes'][0][field]=bad;reject(lambda:A.admit(plan,pair,auth,A.SELECTION,x,cut,prior))
for field,bad in [('pair_terminal',True),('pair_active',False),('boot','old'),('parent',{'pid':99})]:
 x=copy.deepcopy(live);x[field]=bad;reject(lambda:A.admit(plan,pair,auth,A.SELECTION,x,cut,prior))
for field,bad in [('terminal',True),('active',False),('go',{}),('ticket',{'fds':[]}),('start',{}),('binding',{})]:
 x=copy.deepcopy(live);x['children'][0][field]=bad
 if field=='ticket':x['children'][0][field]=copy.deepcopy(live['children'][0]['ticket']);x['children'][0][field]['shard']=1
 reject(lambda:A.admit(plan,pair,auth,A.SELECTION,x,cut,prior))
reject(lambda:A.admit(plan,pair,auth,[(0,0),(0,0),(1,0)],live,cut,prior))
reject(lambda:A.admit(plan,pair,auth,A.SELECTION,live,5700*T,prior))
reject(lambda:A.admit(plan,pair,auth,A.SELECTION,live,cut,prior,scope='ACTUAL'))
for f,v in [('generation',2),('segment',2),('inode',[1,9999])]:
 x=copy.deepcopy(live);x['children'][0]['lanes'][0][f]=v
 reject(lambda:A.recheck(initial,plan,pair,auth,A.SELECTION,x,cut,prior))
assert A.recheck(initial,plan,pair,auth,A.SELECTION,live,cut,prior)==initial
checks+=1
for f,v in [('first_warmup_receive',103*T),('first_warmup_receive',3200*T),('first_warmup_receive',3199*T),('last_witness',200*T),('last_witness',False),('capacity',100000),('capacity',513),('witnesses',482)]:
 x=copy.deepcopy(live);x['children'][0]['lanes'][0][f]=v;reject(lambda:A.admit(plan,pair,auth,A.SELECTION,x,cut,prior))
x=copy.deepcopy(live);x['children'][0]['lanes'][0]['witnesses']=481
assert A.admit(plan,pair,auth,A.SELECTION,x,cut,prior)['status']=='SYNTHETIC_ADMISSION_ONLY_ACTUAL_HOLD'
checks+=1
x=copy.deepcopy(live);x['children'][0]['lanes'][1]['inode']=x['children'][0]['lanes'][0]['inode']
reject(lambda:A.admit(plan,pair,auth,A.SELECTION,x,cut,prior))
print('PASS'   ,checks,'SYNTHETIC_ONLY')
