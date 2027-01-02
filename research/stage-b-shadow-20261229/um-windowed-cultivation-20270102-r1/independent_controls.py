import window as W,partial as C,copy
from fractions import Fraction as Q
n=0
def ck(v):
 global n
 assert v;n+=1
def hold(f):
 try:f()
 except (ValueError,TypeError,KeyError):ck(True)
 else:raise AssertionError('expected hold')
T=1700000040000;g='GEN-4-SEG-8';d={'namespace':'a'*64,'boot':'boot-fixture','symbol':'SYNALTUSDT'}; a={'symbol':d['symbol'],'boot':d['boot'],'clock':'WSL_MONOTONIC_LOCAL_BOOT','source_scope':'mark-fixture','segment':'m','event_ms':T-1000,'boundary_ms':T+480000,'witness_ns':10,'coverage_start_ms':T-2000,'schedule_constant_contiguous':True,'receipt_id':'anchor'};p=W.plan(a,d['namespace'],T,T+120000,11,'B_INTRADAY_LEVERAGE')
def row(j):
 rx=100+j*100;o=T+j*60000;i=41+j; e={'session_id':g,'record_index':i,'received_mono_ns':rx,'open_ms':o,'event_ms':o+59999,'open':'20','close':'20'}; c={'namespace':d['namespace'],'generation':4,'segment':8,'last_index':i,'last_open_ms':o,'last_witness_ns':rx+1,'pending':True};m=dict(a,event_ms=e['event_ms']-1000,witness_ns=rx+2,receipt_id='fixture');return {'event':e,'cursor':c,'witness_mono_ns':rx+1},m,rx+3
def fake(s,e,*,window_phase):return {'state':{'fixture':True},'receipt':{'net':None,'window_id':p['window_id'],'window_phase':window_phase}}
r,m,cut=row(0);first=W.advance_shared(fake,p,None,d,r,m,cut);ck(first['receipt']['window']['phase']=='NORMAL');hold(lambda:W.advance_shared(fake,p,None,dict(d,symbol='OTHERUSDT'),r,m,cut));hold(lambda:W.advance_shared(fake,p,None,d,r,dict(m,source_scope='wrong'),cut));hold(lambda:W.advance_shared(fake,p,None,d,r,dict(m,event_ms=r['event']['event_ms']-6001),cut));hold(lambda:W.advance_shared(fake,p,None,d,r,dict(m,coverage_start_ms=a['event_ms']+1),cut));hold(lambda:W.advance_shared(fake,p,None,d,r,dict(m,witness_ns=cut),cut));hold(lambda:W.advance_shared(fake,p,None,d,r,m,r['witness_mono_ns']));x=copy.deepcopy(r);x['cursor']['pending']=False;hold(lambda:W.advance_shared(fake,p,None,d,x,m,cut));pc={'window_id':p['window_id'],'source_index':r['event']['record_index'],'state_digest':W.digest(first['state']),'durable_witness_ns':cut+1};r2,m2,cut2=row(1);second=W.advance_shared(fake,p,first['state'],d,r2,m2,cut2,pc);ck(second['receipt']['window']['phase']=='FLAT_LOCK');hold(lambda:W.advance_shared(fake,p,first['state'],d,r2,m2,cut2,dict(pc,durable_witness_ns=cut)));hold(lambda:W.advance_shared(fake,p,first['state'],d,r2,m2,cut2,dict(pc,durable_witness_ns=r2['event']['received_mono_ns'])));r3,m3,cut3=row(2);pc2={'window_id':p['window_id'],'source_index':r2['event']['record_index'],'state_digest':W.digest(second['state']),'durable_witness_ns':cut2+1};third=W.advance_shared(fake,p,second['state'],d,r3,m3,cut3,pc2);ck(third['receipt']['window']['phase']=='FINAL_SETTLE' and third['receipt']['net'] is None);hold(lambda:W.advance_shared(fake,p,first['state'],d,r3,m3,cut3,pc));hold(lambda:W.plan(a,d['namespace'],T,T+360000,11,'B_INTRADAY_LEVERAGE'))
# One x across different tier maxima: risk ratio remains at most one, not a venue rule.
for cap in (None,'4','1/2'):
 rule=W.policy_1x({'virtual_ratio_cap':cap,'leverage_fractions':['1']},[{'max_initial_leverage':'3'},{'max_initial_leverage':'20'},{'max_initial_leverage':'1'}]);ck(Q(rule['virtual_ratio_cap'])<=1 and all(max(Q(1),Q(x)*Q(rule['leverage_fractions'][0]))==1 for x in (3,20,1)))
core=C.E.pure_c5();ck(core['reserve_rule'](Q(100),Q(99,100),Q(100),Q(1,2000),Q(1))[0]==99);hold(lambda:core['reserve_rule'](Q(100),Q(1),Q(100),Q(1,2000),Q(1)))
print('INDEPENDENT_WINDOW_PASS',n,'ACTUAL_DB=0 NETWORK=0 ORDERS=0')
