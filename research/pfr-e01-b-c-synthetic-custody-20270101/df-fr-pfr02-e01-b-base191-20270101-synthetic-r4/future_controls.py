"""Synthetic-only proof of future actual guard. No actual entrypoint or source."""
import tempfile,sqlite3,json,copy,os
from pathlib import Path
import observer as O
import adapter as A
n=0
def ck(x):
 global n
 assert x;n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
cfg=A.actual_reference_config();a,b,c=A.RATES
ck(cfg['quoted_bps']=={a:50,b:10,c:25} and cfg['fee_multiplier']=={a:.0025,b:.0005,c:.00125})
ck(cfg['conservative_total_status']==A.A4_SCOPE and cfg['fee_only_status']=='NOMINAL_FEE_ONLY_NOT_EXECUTION_ESTIMATE')
bad=copy.deepcopy(cfg);bad['fee_multiplier'][c]=.0015;reject(lambda:A.build_actual_reference(bad))
receipt=O.a4_receipt();O.valid_a4(receipt);ck(True)
for key,value in [('fixed_commit','1'*40),('repository_path','arbitrary'),('content_sha256','0'*64),('git_blob_sha1','2'*40),('conservative_total_status','MEASURED'),('actual_execution_cost_status','MEASURED')]:
 bad=copy.deepcopy(receipt);bad[key]=value;reject(lambda:O.valid_a4(bad))
bad=copy.deepcopy(receipt);bad['quoted_traded_notional_bps'][c]=100;reject(lambda:O.valid_a4(bad))
bad=copy.deepcopy(receipt);bad['native_l1_multipliers'][c]=.005;reject(lambda:O.valid_a4(bad))
reject(lambda:O.valid_a4({'scope':A.A4_SCOPE,'fixed_commit':'1'*40,'evidence_path':str(Path(__file__)),'evidence_sha256':O.sha(Path(__file__))}))
# Correct receipt alone is not enough if fixed evidence bytes differ.
oldroot=O.R
with tempfile.TemporaryDirectory() as fake:
 O.R=Path(fake);(O.R/'A4-fixed-README.md').write_text('unrelated synthetic file')
 try:reject(lambda:O.valid_a4(receipt))
 finally:O.R=oldroot
# Synthetic folder cannot authorize actual run or touch prior files.
reject(lambda:O.auth(A.observer()))
result=O.static_preflight();ck(result['source_reads']==result['actual_requests']==0 and result['actual_authorization'] is False)
prior={'independent_terminal':'PASS_ACTUAL_C02_COLD_REFERENCE_ONLY','started_once':True,'terminal_success':True,'active':False,'locks':191,'mature':189,'source_identity':'SYNTHETIC','last_source_open_ms':60000*100,'last_generation':1,'last_source_index':100}
b={'source':'SYNTHETIC','scope':'SYNTHETIC'};epoch={'boot':'BOOT','pid':123,'invocation':'INV','start_mono_ns':1}
class Source:
 def service_witness(self):return epoch
snap={'generation':1,'segment':1,'next_source_index':151,'rows':[{'source_index':i,'seq':i,'witness':i*1000+1,'event':{'open_ms':i*60000,'received_mono_ns':i*1000}} for i in range(101,151)]}
with tempfile.TemporaryDirectory() as tmp:
 db=Path(tmp)/'synthetic.sqlite'
 q=sqlite3.connect(db)
 q.executescript("CREATE TABLE meta(singleton INTEGER,scope TEXT,source TEXT,capacity INTEGER);INSERT INTO meta VALUES(1,'SYNTHETIC','SYNTHETIC',100000);CREATE TABLE segments(generation INTEGER,segment INTEGER,last_index INTEGER,state TEXT);INSERT INTO segments VALUES(1,1,150,'ACTIVE');CREATE TABLE sessions(generation INTEGER,connected_mono INTEGER,state TEXT);INSERT INTO sessions VALUES(1,10,'ACTIVE');CREATE TABLE observations(i INTEGER);")
 q.executemany('INSERT INTO observations VALUES(?)',[(i,) for i in range(150)]);q.commit();q.close();os.chmod(db,0o600);inode=O.source_inode(db)
 ck(O.source_admission(Source(),b,epoch,snap,prior,200000,db,inode)==10+23*3600*10**9)
 bad=copy.deepcopy(snap);bad['next_source_index']=150;reject(lambda:O.source_admission(Source(),b,epoch,bad,prior,200000,db,inode))
 bad=copy.deepcopy(prior);bad['last_source_open_ms']=101*60000;reject(lambda:O.source_admission(Source(),b,epoch,snap,bad,200000,db,inode))
 class Changed:
  def service_witness(self):return dict(epoch,invocation='DIFFERENT')
 reject(lambda:O.source_admission(Changed(),b,epoch,snap,prior,200000,db,inode))
 q=sqlite3.connect(db);q.execute('UPDATE meta SET capacity=99999');q.commit();q.close();reject(lambda:O.source_admission(Source(),b,epoch,snap,prior,200000,db,inode))
 q=sqlite3.connect(db);q.execute('UPDATE meta SET capacity=100000');q.commit();q.close();reject(lambda:O.source_admission(Source(),b,epoch,snap,prior,200000,db,(inode[0],inode[1]+1)))
 link=Path(tmp)/'alias.sqlite';link.symlink_to(db);reject(lambda:O.source_inode(link))
print(json.dumps({'status':'PASS_R4_FUTURE_GATE_MOCKED_ONLY','checks':n,'actual_reads':0,'actual_requests':0,'actual_authorization':False,'actual_launch':False}))
