import copy,hashlib
import resolver as R
def refuse(f):
 try:f()
 except ValueError:return
 raise AssertionError('false accept')
sym='SYNTHETICUSDT';src='wss://fstream.binance.com/market/ws/syntheticusdt@kline_1m';now=100*R.NS;boot='fixture'
old={'namespace':'old','db_identity':[1,2],'symbol':sym,'source':src,'boot':boot,'lease_end_ns':200*R.NS}
k={'namespace':'new','db_identity':[1,3],'symbol':sym,'source':src,'boot':boot,'lease_end_ns':200*R.NS}
prior={'namespace':'old','db_stat':[1,2,0,0,0],'fence_stat':[1,4,0,0,0],'lease_end_ns':200*R.NS,'boot':boot,'market_id':'contract','source_sha':hashlib.sha256(src.encode()).hexdigest()}
ka={'scope':'ONE_CONTROLLED_SAME_ROUTE_UM_SUCCESSOR_NO_OLD_MUTATION','expires_mono_ns':200*R.NS,'observed':{'prior':prior}}
l={'scope':'SAME_PRODUCT_NEW_INDEPENDENT_SOURCE_EPOCH','predecessor_namespace':'old','predecessor_db_identity':[1,2],'successor_namespace':'new','successor_db_identity':[1,3],'fence_stat':prior['fence_stat'],'original_lease_end_ns':prior['lease_end_ns'],'old_ledger_reused':False,'cross_gap_economics':False}
cfg={'kline_namespace':'old','kline_db_identity':[1,2],'symbol':sym,'contract_id':'contract','source':'wss://fstream.binance.com/market/stream?streams=syntheticusdt@markPrice','boot':boot,'lease_end_ns':200*R.NS}
mark={'cfg':cfg,'scope':'UM_SHARED_MARK_SOURCE_REFERENCE_ONLY','mark_namespace':'mark'}
ma={'scope':'ONE_SHARED_NONFROZEN_UM_MARK_ONLY_RESIDENT_LEASE_R2','expires_mono_ns':190*R.NS}
fact={'scope':'UM_MARK_SCHEDULE_LOCAL_INDICATIVE_ONLY','kline_namespace':'old','symbol':sym,'contract_id':'contract','boot':boot,'clock':'fixture','generation':1,'segment':2,'event_ms':4000,'next_funding_ms':7000,'received_mono_ns':98*R.NS,'witness_mono_ns':99*R.NS,'absolute_clock':'UNKNOWN','funding_rate_status':'UNKNOWN_NOT_FINAL'}
ks={'generation':1,'segment':1,'count':1,'connected_mono_ns':90*R.NS,'segment_first_received_ns':91*R.NS,'segment_first_witness_ns':92*R.NS,'last_received_ns':91*R.NS,'last_witness_ns':92*R.NS}
pair=[(1,1000,1,2,96*R.NS,97*R.NS,7000,1),(2,4000,1,2,98*R.NS,99*R.NS,7000,1)]
args=[k,ka,l,old,mark,ma,fact,pair,ks,now,boot]
f,p=R.pure(*args);assert set(f)==set(fact) and f['kline_namespace']=='new' and p['old_ledger_reused'] is False
for i,k2,v in ((2,'cross_gap_economics',True),(2,'predecessor_namespace','other'),(6,'received_mono_ns',91*R.NS),(6,'witness_mono_ns',now+1),(8,'segment_first_witness_ns',99*R.NS),(0,'symbol','OTHERUSDT'),(0,'lease_end_ns',now)):
 a=copy.deepcopy(args);a[i][k2]=v;refuse(lambda:R.pure(*a))
a=copy.deepcopy(args);a[7][0]=(1,1000,1,2,91*R.NS,97*R.NS,7000,1);refuse(lambda:R.pure(*a))
a=copy.deepcopy(args);a[5]['expires_mono_ns']=201*R.NS;refuse(lambda:R.pure(*a))
refuse(R.resolve)
print('PASS same-product lineage adaptation, fresh successor segment witness, seven mismatch/stale/lease refusals, source-only actual refusal; actual reads=0')

om=dict(mark,mark_db_identity=[1,9]);new=dict(om,cfg=dict(cfg,kline_namespace='new',kline_db_identity=[1,3]),mark_namespace='newmark',mark_db_identity=[1,10])
mp={'old_namespace':'mark','old_db_stat':[1,9,0,0,0],'route_sha':hashlib.sha256(cfg['source'].encode()).hexdigest(),'boot':boot,'lease_end_ns':190*R.NS}
nma={'scope':'ONE_CONTROLLED_SAME_ROUTE_MARK_SUCCESSOR_NO_OLD_MUTATION','expires_mono_ns':180*R.NS,'observed':{'prior':mp}}
ml={'scope':'SAME_PRODUCT_NEW_INDEPENDENT_MARK_EPOCH','predecessor_namespace':'mark','predecessor_db_identity':[1,9],'successor_namespace':'newmark','successor_db_identity':[1,10],'original_lease_end_ns':190*R.NS,'old_ledger_reused':False,'cross_gap_economics':False}
newfact=dict(fact,kline_namespace='new')
nargs=[k,old,om,ma,new,nma,ml,newfact,now]
assert R.mark_successor_pure(*nargs)==fact
for i,k2,v in ((4,'mark_namespace','mark'),(4,'mark_db_identity',[1,9]),(6,'predecessor_namespace','other'),(6,'cross_gap_economics',True),(5,'expires_mono_ns',191*R.NS),(7,'kline_namespace','old'),(7,'contract_id','other')):
 a=copy.deepcopy(nargs);a[i][k2]=v;refuse(lambda:R.mark_successor_pure(*a))
a=copy.deepcopy(nargs);a[4]['cfg']['symbol']='OTHERUSDT';refuse(lambda:R.mark_successor_pure(*a))
print('PASS new Mark lineage and eight focused refusals; actual requests=0')
