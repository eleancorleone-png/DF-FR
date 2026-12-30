"""R2r1 targeted durable preheat authority controls; no actual source reads."""
import json,os,time,copy
from pathlib import Path
import observer as O
R=Path(__file__).resolve().parent
os.umask(0o077)
D=R/'marker-controls-r1';D.mkdir(mode=0o700)
C=O.build_consumer(False);source=O.source_module();fixture=C.r3.fixture(3031,52)
base=time.monotonic_ns()-1000000
def item(i,rx,w):
 v=fixture[i-1]
 return {'event':{'source':'fixture:SPOT:MARKER','session_id':'GEN-1-SEG-1','record_index':i,'received_mono_ns':rx,'open_ms':(i+1000)*60000,'event_ms':(i+1001)*60000,'open':str(v['open']),'high':str(v['high']),'low':str(v['low']),'close':str(v['close']),'base_qty':str(v['base_qty'])},'source_index':i+1000,'seq':i+500,'witness':w}
rows=[item(i,base+i*1000,base+i*1000+10) for i in range(1,51)]
cut=time.monotonic_ns();pre,cursor=O.prepare_preheat({'rows':rows,'offset':1000,'next_source_index':1051},cut)
epoch={'boot':'ARTIFICIAL','pid':1,'invocation':'ARTIFICIAL','start_mono_ns':base-1,'fragment':'fixture'}
checks=[]
def ck(s,v):
 if not v:raise AssertionError(s)
 checks.append(s)
def ref(s,fn):
 try:fn()
 except ValueError:checks.append(s)
 else:raise AssertionError(s)
a=O.durable_preheat(D,pre,cursor,cut,epoch,source.store,lambda:None)
marker=source.read(D/'preheat-marker.private.json');arm=source.read(D/'preheat-armed.private.json')
ck('durable preheat marker exact exposed-only 49 records',len(marker['rows'])==49 and marker['scope']=='EXPOSED_PREHEAT_ONLY_NO_DECISIONS' and marker['cursor']=={'offset':1001,'next_source_index':1051} and marker['startup_cut']==cut and max(x['witness'] for x in marker['rows'])<=cut)
ck('arm independent postcommit sample and source marker pin',arm['marker_sha256']==a['marker_sha256']==O.h(D/'preheat-marker.private.json') and arm['armed_mono_ns']==a['armed_mono_ns'] and cut<a['armed_mono_ns']<a['durable_arm_completion_mono_ns'] and a['arm_sha256']==O.h(D/'preheat-armed.private.json'))
stale=item(51,a['durable_arm_completion_mono_ns']-1,a['durable_arm_completion_mono_ns']+1);stale['event']['record_index']=50
ref('receipt after startup but before durable arm rejected',lambda:O.fresh_bootstrap(pre,stale,a['durable_arm_completion_mono_ns']))
rx=time.monotonic_ns();w=time.monotonic_ns();fresh=item(51,rx,w);fresh['event']['record_index']=50
bootstrap=O.fresh_bootstrap(pre,fresh,a['durable_arm_completion_mono_ns']);ck('strict new receipt after durable marker',len(bootstrap)==50 and fresh['event']['received_mono_ns']>a['durable_arm_completion_mono_ns'])
v=O.warmup(C,bootstrap);v['state']['preheat_authority']=copy.deepcopy(a);v['receipt']['preheat_authority']=copy.deepcopy(a)
db=D/'synthetic.sqlite';O.init_db(db);O.persist(db,fresh,v['state'],v['receipt']);z=O.previous(db)
ck('first decision binds durable preheat authority in persisted state and receipt',json.loads(z[5])['preheat_authority']==json.loads(z[6])['preheat_authority']==a and z[2]>a['durable_arm_completion_mono_ns'] and z[-1]>z[-2]>z[3])
result={'status':'PASS_R2R1_DURABLE_FRESH_AUTHORITY_TARGETED_SYNTHETIC','checks':len(checks),'check_ids':checks,'actual_source_reads':0,'new_ws':0,'new_get':0,'real_orders':0}
with (D/'technical.json').open('x') as f:json.dump(result,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(result,sort_keys=True))
