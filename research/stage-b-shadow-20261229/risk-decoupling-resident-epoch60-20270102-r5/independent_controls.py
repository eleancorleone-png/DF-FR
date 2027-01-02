import binding as b,copy
n=0
def ck(x):
 global n
 assert x;n+=1
def refuse(fn):
 try:fn()
 except ValueError:ck(True)
 else:raise AssertionError('false accept')
N=b.NS;cn=100*N; rcut=cn+60*60*N+2; cut=rcut+51*60*N; l={'old_db_identity':[1,2],'new_db_identity':[1,3],'namespace':'NEW','boot':'B','source':b.SOURCE,'lease_expiry_ns':cut+5000*N+11*N};c={'source_db_identity':[1,2],'namespace':'OLD','boot':'B','last_exposure':{'open_ms':1},'cold_complete_mono_ns':1};ep={'boot':'B','start_mono_ns':cn-1}; z={'scope':b.SCOPE,'source':b.SOURCE};end=b.lease_bound(l,cn);ck(end==l['lease_expiry_ns']-11*N);ck(b.lease_bound(dict(l,lease_expiry_ns=cn+999999*N),cn)==cn+23*3600*N)
r={'status':'GO_FIRST60_SOURCE_ONLY_INDEPENDENT','source_epoch':ep,'namespace':l['namespace'],'db_identity':l['new_db_identity'],'generation':3,'segment':7,'first60_source_index':60,'first60_seq':1000,'first60_open_ms':60*60000,'first60_receive_ns':rcut-2,'first60_witness_ns':rcut-1,'readiness_cut_ns':rcut,'lease_end_ns':end,'source_readiness_sha':'SYNTHETIC','old_history_excluded':True,'source_payload_reads':0,'new_requests':0};res={'scope':'INDEPENDENTLY_ADMITTED_REFERENCE_ONLY','attempts':24,'seconds':86400};b.validate_ready(r,res,ep,l,c);ck(True)
for k,v in [('first60_source_index',59),('first60_witness_ns',rcut),('generation',True),('old_history_excluded',False),('db_identity',[1,2]),('source_payload_reads',1)]:refuse(lambda:b.validate_ready(dict(r,**{k:v}),res,ep,l,c))
rows=[{'source_index':i,'seq':1000+i-60,'witness':rcut+(i-60)*60*N+1,'event':{'source':b.SOURCE,'session_id':b.session(l,3,7),'open_ms':i*60000,'received_mono_ns':rcut+(i-60)*60*N}} for i in range(61,111)];snap={'generation':3,'segment':7,'rows':rows,'next_source_index':111,'offset':60};ck(b.geometry(c,ep,z,snap,cut,l,r,cn,110,b.NEW_CAP-61)==end)
refuse(lambda:b.geometry(c,ep,z,snap,cut,l,r,cn,110,b.NEW_CAP-60));refuse(lambda:b.geometry(c,ep,z,snap,cut,l,r,cn,110,109));refuse(lambda:b.geometry(c,ep,z,snap,end-b.RUNWAY*N+1,l,r,cn,110,110));refuse(lambda:b.geometry(c,ep,z,dict(snap,segment=8),cut,l,r,cn,110,110))
x=copy.deepcopy(snap);x['rows'][0]['event']['received_mono_ns']=rcut;refuse(lambda:b.geometry(c,ep,z,x,cut,l,r,cn,110,110));x=copy.deepcopy(snap);x['rows'][22]['event']['session_id']='STALE';refuse(lambda:b.geometry(c,ep,z,x,cut,l,r,cn,110,110));x=copy.deepcopy(snap);x['rows'][45]['seq']+=1;refuse(lambda:b.geometry(c,ep,z,x,cut,l,r,cn,110,110))
print('INDEPENDENT_R5_PASS',n,'ACTUAL_DB=0 PAYLOAD=0 NETWORK=0 START=0')
