import admission as A
import hashlib,copy
N=10**9
old={'scope':'ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY','namespace':'old','path':'/old','db_identity':[1,1],'source':'wss://fstream.binance.com/market/ws/fixtureusdt@kline_1m','symbol':'FIXTUREUSDT','boot':'boot','lease_end_ns':100*N,'capacity':100}
k=dict(old,namespace='new',path='/new',db_identity=[1,2],lease_end_ns=90*N)
oa={'observed':{'market_id':'fixture'}}
prior={'namespace':'old','db_stat':[1,1,0,0,0],'fence_stat':[1,4,0,0,0],'lease_end_ns':100*N,'boot':'boot','market_id':'fixture','source_sha':hashlib.sha256(k['source'].encode()).hexdigest()}
ka={'scope':'ONE_CONTROLLED_SAME_ROUTE_UM_SUCCESSOR_NO_OLD_MUTATION','observed':{'prior':prior},'expires_mono_ns':90*N}
l={'scope':'SAME_PRODUCT_NEW_INDEPENDENT_SOURCE_EPOCH','predecessor_namespace':'old','predecessor_db_identity':[1,1],'successor_namespace':'new','successor_db_identity':[1,2],'fence_stat':prior['fence_stat'],'original_lease_end_ns':100*N,'old_ledger_reused':False,'cross_gap_economics':False}
cfg={'kline_namespace':'old','kline_db_identity':[1,1],'symbol':'FIXTUREUSDT','source':'wss://fstream.binance.com/market/stream?streams=fixtureusdt@markPrice','contract_id':'fixture','boot':'boot','listing':1234567890123,'lease_end_ns':100*N}
mark={'scope':A.M.SCOPE,'cfg':cfg}
ma={'scope':'ONE_SHARED_NONFROZEN_UM_MARK_ONLY_RESIDENT_LEASE_R2','expires_mono_ns':85*N}
args=[old,oa,k,ka,l,mark,ma,10*N,'boot']
out=A.pure_lineage(*args);assert out['kline_namespace']=='new' and out['lease_end_ns']==90*N
checks=1
for idx,key,v in ((0,'namespace','wrong'),(2,'namespace','old'),(2,'db_identity',[1,1]),(2,'source','wrong'),(4,'old_ledger_reused',True),(4,'cross_gap_economics',True),(4,'original_lease_end_ns',101*N),(6,'expires_mono_ns',101*N),(2,'lease_end_ns',101*N)):
 a=copy.deepcopy(args);a[idx][key]=v
 try:A.pure_lineage(*a);raise AssertionError('expected rejection')
 except ValueError:checks+=1
a=copy.deepcopy(args);a[7]=85*N
try:A.pure_lineage(*a);raise AssertionError('expired')
except ValueError:checks+=1
ob={'prior':{'lease_end_ns':85*N}}
auth={'scope':A.AUTH_SCOPE,'observed':ob,'created_mono_ns':10*N,'expires_mono_ns':85*N,'max_attempts':21,'max_streak':6}
A.authorize(auth,ob,11*N);checks+=1
for key,v in (('max_attempts',24),('expires_mono_ns',86*N)):
 a=dict(auth);a[key]=v
 try:A.authorize(a,ob,11*N);raise AssertionError('budget')
 except ValueError:checks+=1
assert A.actual()==78;checks+=1
# Actual native schema projection: no payload, synthetic temporary metadata only.
import os,tempfile,sqlite3
with tempfile.TemporaryDirectory(dir=A.R) as td:
 db=A.Path(td)/'events.sqlite';q=sqlite3.connect(db);os.chmod(db,0o600)
 q.executescript("PRAGMA application_id=1145457995; PRAGMA user_version=1; CREATE TABLE meta(scope,source,field_kind,capacity); CREATE TABLE sessions(g,state); CREATE TABLE observations(received_mono,witness_mono); CREATE TABLE quality(key,n);")
 q.execute("PRAGMA application_id="+str(A.M.APP))
 q.execute("INSERT INTO meta VALUES(?,?,?,?)",(A.M.SCOPE,cfg['source'],'MARK_INDEX_INDICATIVE_FUNDING',A.M.CAP))
 q.executemany("INSERT INTO sessions VALUES(?,?)",[(1,'INTERRUPTED'),(2,'INTERRUPTED')])
 q.executemany("INSERT INTO observations VALUES(?,?)",[(i*2,i*2+1)for i in range(915)])
 q.executemany("INSERT INTO quality VALUES(?,0)",[(x,)for x in ('prior_missing_witness','conflict','invalid','out_of_order','capacity')]);q.commit()
 assert A.old_metadata(db,cfg)=={'observations':915,'witnesses':915,'interrupted_sessions':2};checks+=1
 for update,reset in (("UPDATE sessions SET state='ACTIVE' WHERE g=1","UPDATE sessions SET state='INTERRUPTED' WHERE g=1"),("UPDATE observations SET witness_mono=0 WHERE received_mono=0","UPDATE observations SET witness_mono=1 WHERE received_mono=0"),("UPDATE quality SET n=1 WHERE key='invalid'","UPDATE quality SET n=0 WHERE key='invalid'")):
  q.execute(update);q.commit()
  try:A.old_metadata(db,cfg);raise AssertionError('old journal gate')
  except ValueError:checks+=1
  q.execute(reset);q.commit()
 q.close()
print('SOURCE_ONLY_CONTROLS_PASS',checks)
