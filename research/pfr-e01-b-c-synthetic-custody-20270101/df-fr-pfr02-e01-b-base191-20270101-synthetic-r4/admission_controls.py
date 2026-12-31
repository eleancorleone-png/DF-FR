import copy,json
from admission import *
n=0
def ck(x):
 global n
 assert x;n+=1
def reject_reason(reason,fn):
 try:fn()
 except ValueError as e:ck(str(e)==reason)
 else:raise AssertionError(reason)
prior={'independent_terminal':'PASS_ACTUAL_C02_COLD_REFERENCE_ONLY','started_once':True,'terminal_success':True,'active':False,'locks':191,'mature':189,'source_identity':'SYNTHETIC_SOURCE','last_source_open_ms':60000*100,'last_generation':1,'last_source_index':100}
epoch={'boot':'SYNTHETIC_BOOT','invocation':'SYNTHETIC_INVOCATION','source_identity':'SYNTHETIC_SOURCE','pid':123,'start_mono_ns':1}
source={'active':True,'hold':False,'boot':epoch['boot'],'invocation':epoch['invocation'],'identity':epoch['source_identity'],'connected_mono_ns':10,'total_observations':500,'generation':1,'segment':1,'latest_source_index':150}
snap=[{'generation':1,'segment':1,'index':i,'seq':i,'open_ms':60000*i,'received_mono_ns':1000*i,'witness_mono_ns':1000*i+1} for i in range(101,151)]
cut=200000
ck(check(prior,epoch,source,snap,cut)['fresh_locks']==191)
ck(check(prior,epoch,source,snap,cut)['mature_target']==189)
def p(**kw):return lambda:check(dict(prior,**kw),epoch,source,snap,cut)
def src(**kw):return lambda:check(prior,epoch,dict(source,**kw),snap,cut)
reject_reason('PRIOR_C02_CLOSURE',p(active=True));reject_reason('PRIOR_C02_CLOSURE',p(mature=188))
reject_reason('SOURCE_AUTHORITY',src(hold=True));reject_reason('SOURCE_AUTHORITY',src(invocation='CHANGED'))
reject_reason('SOURCE_TECHNICAL',src(total_observations=True));reject_reason('CLOCK',src(connected_mono_ns=0))
reject_reason('JOURNAL_HEADROOM',src(total_observations=SOURCE_CAPACITY-191))
ck(check(prior,epoch,dict(source,total_observations=SOURCE_CAPACITY-192),snap,cut)['fresh_locks']==191)
deadline=source['connected_mono_ns']+ROTATE_S*10**9
ck(check(prior,epoch,source,snap,deadline-OUTER_S*10**9)['fresh_locks']==191)
reject_reason('ROTATION_RUNWAY',lambda:check(prior,epoch,source,snap,deadline-OUTER_S*10**9+1))
reject_reason('WARMUP_COUNT',lambda:check(prior,epoch,source,snap[:-1],cut))
bad=copy.deepcopy(snap);bad[10]['index']+=1;reject_reason('WARMUP_CONTINUITY',lambda:check(prior,epoch,source,bad,cut))
bad=copy.deepcopy(snap);bad[10]['witness_mono_ns']=cut+1;reject_reason('ROW_SCOPE',lambda:check(prior,epoch,source,bad,cut))
reject_reason('NO_OVERLAP_PRIOR_C02',p(last_source_open_ms=snap[0]['open_ms']))
reject_reason('NO_OVERLAP_PRIOR_INDEX',p(last_source_index=snap[0]['index']))
reject_reason('GENERATION_REWIND',p(last_generation=2))
bad=[dict(x,generation=2,index=i) for i,x in enumerate(snap,1)]
ck(check(prior,epoch,dict(source,generation=2,latest_source_index=50),bad,cut)['fresh_locks']==191)
bad=[dict(x,open_ms=x['open_ms']-60000) for x in bad]
reject_reason('NO_OVERLAP_PRIOR_C02',lambda:check(prior,epoch,dict(source,generation=2,latest_source_index=50),bad,cut))
print(json.dumps({'status':'PASS_BASE191_SYNTHETIC_ADMISSION_ONLY','checks':n,'actual_reads':0,'actual_requests':0,'actual_authorization':False,'source_modification':False}))
