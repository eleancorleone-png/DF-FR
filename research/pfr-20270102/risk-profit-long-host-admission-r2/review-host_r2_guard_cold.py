import importlib.util,sys,hashlib,copy,tempfile,sqlite3
from types import SimpleNamespace
from pathlib import Path
H=Path.home();n=0
def ck(x):
 global n
 assert x,n+1;n+=1
def bad(fn):
 try:fn()
 except (ValueError,KeyError,FileNotFoundError):ck(True)
 else:ck(False)
def load(t,pin):
 p=H/f'df-fr-risk-{t}-long-host-20270102-source-only-r2/observer.py';ck(hashlib.sha256(p.read_bytes()).hexdigest()==pin);sp=importlib.util.spec_from_file_location('host_'+t,p);m=importlib.util.module_from_spec(sp);sys.modules[sp.name]=m;sp.loader.exec_module(m);return m
a=load('decoupling','7322dfe9bab68929e329bae52b1d253aba203cc2c07322d82b14d15f5e74b21f');b=load('supply','09c7bd779da437cfc080a44b1ace4fbcaf885ac092d84dd32c317e0494fdcd5c')
for m in (a,b):
 orig=m.subprocess.run
 try:
  for out,rc,allowed in [('df-fr-usdm-source.service loaded active running',0,True),('df-fr-spot-recovery-stage-20270101.service loaded active running',0,True),(m.UNIT+'.service loaded activating start',0,True),(m.UNIT+'.service loaded active running\ndf-fr-spot-recovery-stage-20270101.service loaded active running',0,True),(m.UNIT+'-other.service loaded active running',0,False),(m.UNIT+'.service loaded active running\ndf-fr-resident-observer-operational-lifecycle-20270102.service loaded activating start',0,False),('df-fr-resident-observer-unknown.service loaded active running',0,False),('',2,False)]:
   def run(args,**kw):
    assert args==['systemctl','--user','list-units','--type=service','--state=active,activating','--no-legend','--no-pager'];return SimpleNamespace(stdout=out,returncode=rc)
   m.subprocess.run=run
   if allowed:m.no_overlap();ck(True)
   else:bad(m.no_overlap)
 finally:m.subprocess.run=orig
rel='SAME_HEALTHY_SOURCE_SEPARATE_FRESH_WINDOW'
records=[{'locks':75,'mature':73,'pending':2,'status':'PARTIAL_HOLD_PRESERVED','reason':'SOURCE_NOT_ACTIVE'},{'locks':191,'mature':189,'pending':2,'status':'SEGMENT_COMPLETE_OPERATIONAL_ONLY','reason':'COMPLETE'}]
z={'status':a.CUT,'fixed_pins':60,'records':records,'byte_exact_replays':266,'source_metadata_rows':366,'historical_relations':[rel,'NEW_SOURCE_EPOCH'],'successor_eligibility_relation':rel,'formal_qualification':'NOT_EVALUATED','disjoint':True,'splice':False,'separate_capital':True,'qualification':'NOT_EVALUATED','new_requests':0,'actual_orders':0}
tech={'status':'BOUNDED_TWO_ATTEMPTS_OPERATIONAL_ONLY','records':records,'aggregate_return':'NOT_COMPUTED_NO_SPLICING','qualification':'NOT_EVALUATED','new_requests':0,'actual_orders':0}
final={'status':'FINAL_OPERATIONAL_LIFECYCLE_ONLY_NOT_FINANCIAL','actual_orders':0}
c={'relation':rel,'last_authority':{'source':a.SOURCE,'namespace':'n','db_identity':[2,4],'generation':3,'segment':6,'boot':'FAKE','invocation':'SYNTHETIC','start_ns':10},'last_exposure':{'source_index':900,'seq':997,'received_ns':100,'witness_ns':101,'open_ms':60000},'last_done_mono_ns':103,'terminal_ready_ns':105,'cold_complete_mono_ns':110}
a.lifecycle_cold_contract(z,c,tech,final);ck(True)
for field,val in [('fixed_pins',59),('new_requests',1),('actual_orders',1),('separate_capital',False),('qualification','PASS')]:bad(lambda:a.lifecycle_cold_contract(dict(z,**{field:val}),c,tech,final))
for field,val in [('locks',190),('status','PARTIAL_HOLD_PRESERVED'),('reason','SOURCE_NOT_ACTIVE'),('pending',1)]:
 r=copy.deepcopy(records);r[-1][field]=val;bad(lambda:a.lifecycle_cold_contract(dict(z,records=r),c,tech,final))
q={'authority':c['last_authority']};t={'exposure':c['last_exposure'],'status':'SEGMENT_COMPLETE_OPERATIONAL_ONLY','reason':'COMPLETE','native':{'decision_rows':191,'witnessed_locks':191,'mature_intervals':189,'pending_unscored':2,'orphan_rows':0,'last_complete_done_ns':103},'cut_ns':104};seal={'terminal_sha256':a.digest(t),'ready_ns':105}
last=(240,900,997,100,101,102,103);counts=(191,191,50,240)
a.lifecycle_last_contract(c,q,t,seal,last,counts);ck(True)
for col in (0,1,2,3,4,5,6):
 wrong=list(last);wrong[col]=0;bad(lambda:a.lifecycle_last_contract(c,q,t,seal,tuple(wrong),counts))
bad(lambda:a.lifecycle_last_contract(c,q,t,dict(seal,ready_ns=104),last,counts))
# Future route review safe schema, generated only from invented values.
z={'status':b.CUT,'fixed_pins':70,'decision_locks':191,'mature_reference_intervals':189,'pending_unscored':2,'byte_exact_replays':191,'source_metadata_rows':241,'independent_route_arithmetic_checks':756,'shared_proposal_attempts':78,'formal_qualification':'NOT_EVALUATED','successor_eligibility_relation':rel,'splice':False,'new_requests':0,'actual_orders':0}
pins={f'fixture{i}':'a'*64 for i in range(70)};auth={'scope':'ONE_STRICT_RISK_DECOUPLING_REFERENCE_191_ONLY','pins':pins,'source':b.SOURCE,'generation':3,'segment':6,'source_epoch':{'boot':'FAKE','invocation':'SYNTHETIC','start_mono_ns':10},'exposure_sha256':'x','cost_basis':'FIXED_NOMINAL_10BP_ONE_WAY_NOT_ACTUAL'}
manifest={'kind':'ACTUAL_FUTURE','unit':'df-fr-resident-observer-risk-decoupling-long-20270102','candidate':str(b.OP/'observer.py'),'pins':pins,'runtime_s':12090,'fixture_mode':None,'wrapper_sha256':b.WPIN}
term={'started':True,'service_result':'success','exit_code_kind':'exited','exit_status':'0','child_final_present':True,'child_technical_present':True,'child_hold_present':False}
tech={'status':'PASS_RISK_DECOUPLING_LONG_REFERENCE_ONLY','decision_locks':191,'mature_reference_intervals':189,'pending_unscored':2,'formal_qualification':'NOT_EVALUATED','new_ws':0,'new_get':0,'real_orders':0}
final={'status':'FINAL_GUARDED_RISK_DECOUPLING_LONG_REFERENCE_ONLY'}
proof={'exposure_sha256':'x','cost_basis':auth['cost_basis'],'post_arm_readback_ns':90};prior={'boot':'FAKE','namespace':'n','source_db_identity':[2,4],'cold_complete_mono_ns':80}
b.route_cold_contract(z,c,tech,final,auth,manifest,term,proof,prior);ck(True)
for field,val in [('independent_route_arithmetic_checks',755),('shared_proposal_attempts',77),('fixed_pins',69),('actual_orders',1),('new_requests',1),('successor_eligibility_relation','HOLD')]:bad(lambda:b.route_cold_contract(dict(z,**{field:val}),c,tech,final,auth,manifest,term,proof,prior))
for field,val in [('child_hold_present',True),('exit_status','1'),('started',False)]:bad(lambda:b.route_cold_contract(z,c,tech,final,auth,manifest,dict(term,**{field:val}),proof,prior))
for field,val in [('source_epoch',dict(auth['source_epoch'],invocation='WRONG')),('generation',2),('source','WRONG')]:bad(lambda:b.route_cold_contract(z,c,tech,final,dict(auth,**{field:val}),manifest,term,proof,prior))
b.route_last_contract(c,last,counts);ck(True)
for wrong in ((191,190,50,240),(191,191,49,240),(191,191,50,241)):bad(lambda:b.route_last_contract(c,last,wrong))
for col in (0,1,2,3,4,5,6):
 wrong=list(last);wrong[col]=0;bad(lambda:b.route_last_contract(c,tuple(wrong),counts))
print('PASS_TWO_R2_GUARD_COLD_SOURCE_ONLY',n)
