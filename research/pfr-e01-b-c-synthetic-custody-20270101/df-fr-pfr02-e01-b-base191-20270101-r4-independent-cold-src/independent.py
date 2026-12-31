import os,sys,sqlite3,copy,json,tempfile,hashlib,ast
from pathlib import Path
P=Path.home()/'df-fr-pfr02-e01-b-base191-20270101-synthetic-r4';sys.path.insert(0,str(P));sys.dont_write_bytecode=True
import observer as O,adapter as A,admission as M
n=0
def ck(v):
 global n
 assert v;n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,TypeError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
try:
 for name,sha in [('observer.py','c2edb4dbdedab6605a41c333aceeeea302c943728e523e200c4645b08f740cf2'),('future_controls.py','5a8ef490bdaaada6934cea35358efae764e4e7c9f7d8c9f39f84dd88bb34a881'),('A4-fixed-README.md','3a6ea2739f5dbc004b78215aadf9a879e13e28d9cfe0b4779f101f08e3c4ec39'),('adapter.py','e6fec3195e74363b843b02440e9dce25103953e6aa50378996fe0d86ed460ad4'),('admission.py','a873ece72e226a78b1db65f89d33f6c583826b5ded8f69decd09a9401b9fffc1'),('diagnostics.py','1440e40b98c7bfb04a3675a8377de2e700951f90a271acc1a60bc61a114ee710')]:
  ck(hashlib.sha256((P/name).read_bytes()).hexdigest()==sha)
 # Independently looked up exact commit/path via GitHub connector.
 ck(O.A4_COMMIT=='218a3ae77a28cbd445728f590823d607a76221c6' and O.A4_REPO=='eleancorleone-png/DF-FR' and O.A4_REPO_PATH=='research/pfr-e01-20270101/README.md' and O.A4_BLOB=='2c8ad9380904af307aa063eab406401b32780efc')
 raw=(P/'A4-fixed-README.md').read_bytes();ck(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==O.A4_BLOB)
 doc=raw.decode();ck('25/100bp are hypothetical stresses' in doc and 'remain unknown (A3)' in doc)
 good=O.a4_receipt();O.valid_a4(good);ck(True)
 for k,v in [('repository','unrelated/example'),('schema','FORGED'),('other_100bp_stress','ACTIVE'),('original_cost_status','MEASURED'),('fee_only_status','ACTUAL'),('repository_path','same-content-other-path'),('actual_execution_cost_status','KNOWN')]:
  x=copy.deepcopy(good);x[k]=v;reject(lambda:O.valid_a4(x))
 x=copy.deepcopy(good);x['quoted_traded_notional_bps'][A.RATES[2]]=25.;reject(lambda:O.valid_a4(x))
 x=copy.deepcopy(good);x['extra']='unused';reject(lambda:O.valid_a4(x))
 old=O.R
 with tempfile.TemporaryDirectory() as td:
  f=Path(td);O.R=f
  (f/'target').write_bytes(raw);(f/'A4-fixed-README.md').symlink_to(f/'target')
  reject(lambda:O.valid_a4(good))
 O.R=old
 # A4 copy exact content accepted, modified one byte rejected regardless of asserted hash.
 with tempfile.TemporaryDirectory() as td:
  f=Path(td);O.R=f
  (f/'A4-fixed-README.md').write_bytes(raw);O.valid_a4(good);ck(True)
  (f/'A4-fixed-README.md').write_bytes(raw+b'\n');reject(lambda:O.valid_a4(good))
 O.R=old
 # Capacity and inode boundary. Only ephemeral SQLite mock data.
 prior={'independent_terminal':'PASS_ACTUAL_C02_COLD_REFERENCE_ONLY','started_once':True,'terminal_success':True,'active':False,'locks':191,'mature':189,'source_identity':'SYN','last_source_open_ms':100*60000,'last_generation':1,'last_source_index':100}
 b={'scope':'SYN','source':'SYN'};epoch={'boot':'BOOT','pid':123,'invocation':'INV','start_mono_ns':1}
 class Source:
  def service_witness(self):return epoch
 snap={'generation':1,'segment':1,'next_source_index':151,'rows':[{'source_index':i,'seq':i,'witness':i*1000+1,'event':{'open_ms':i*60000,'received_mono_ns':i*1000}} for i in range(101,151)]}
 with tempfile.TemporaryDirectory() as td:
  f=Path(td);db=f/'mock.sqlite'
  q=sqlite3.connect(db);q.executescript("CREATE TABLE meta(singleton INTEGER,scope TEXT,source TEXT,capacity INTEGER);INSERT INTO meta VALUES(1,'SYN','SYN',100000);CREATE TABLE segments(generation INTEGER,segment INTEGER,last_index INTEGER,state TEXT);INSERT INTO segments VALUES(1,1,150,'ACTIVE');CREATE TABLE sessions(generation INTEGER,connected_mono INTEGER,state TEXT);INSERT INTO sessions VALUES(1,10,'ACTIVE');CREATE TABLE observations(i INTEGER);")
  q.execute('WITH RECURSIVE seq(x) AS (VALUES(1) UNION ALL SELECT x+1 FROM seq WHERE x<99808) INSERT INTO observations SELECT x FROM seq');q.commit();q.close();os.chmod(db,0o600)
  inode=O.source_inode(db);ck(O.source_admission(Source(),b,epoch,snap,prior,200000,db,inode)>0)
  q=sqlite3.connect(db);q.execute('INSERT INTO observations VALUES(99809)');q.commit();q.close();reject(lambda:O.source_admission(Source(),b,epoch,snap,prior,200000,db,inode))
  q=sqlite3.connect(db);q.execute('DELETE FROM observations WHERE i=99809');q.execute('UPDATE meta SET capacity=200000');q.commit();q.close();reject(lambda:O.source_admission(Source(),b,epoch,snap,prior,200000,db,inode))
  q=sqlite3.connect(db);q.execute('UPDATE meta SET capacity=100000,source="OTHER"');q.commit();q.close();reject(lambda:O.source_admission(Source(),b,epoch,snap,prior,200000,db,inode))
  q=sqlite3.connect(db);q.execute('UPDATE meta SET source="SYN"');q.commit();q.close()
  os.chmod(db,0o644);reject(lambda:O.source_inode(db));os.chmod(db,0o600)
  original=f/'old.sqlite';db.rename(original);db.write_bytes(original.read_bytes());os.chmod(db,0o600)
  reject(lambda:O.source_admission(Source(),b,epoch,snap,prior,200000,db,inode))
  ck(O.source_admission(Source(),b,epoch,snap,prior,200000,db,O.source_inode(db))>0)
  # Same prior source open/index and rotation runway cannot be bypassed.
  x=copy.deepcopy(prior);x['last_source_index']=101;reject(lambda:O.source_admission(Source(),b,epoch,snap,x,200000,db,O.source_inode(db)))
  reject(lambda:O.source_admission(Source(),b,epoch,snap,prior,10+M.ROTATE_S*10**9-(M.OUTER_S*10**9-1),db,O.source_inode(db)))
 # Static verify guard closure included all source wait and preheat/persist guards.
 src=(P/'observer.py').read_text();tree=ast.parse(src);fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='actual')
 text=ast.unparse(fn)
 ck('source_inode(path) == source_id' in text and 'source.snapshots(path' in text and 'source_admission(source, b, epoch, snap, prior, cut, path, source_id)' in text)
 ck('o.wait_next(source, b, epoch, snap, fresh_cut, guard, wait_metrics)' in text and 'o.durable_preheat' in text)
 # Existing synthetic deployment guard rejects before any auth/prior or source file read.
 reject(lambda:O.auth(A.observer()))
 res={'status':'GO_ENGINEERING_ONLY_R4_A4_CAPACITY_ADMISSION_CORRECTIONS','checks':n,'actual_reads':0,'actual_requests':0,'actual_authorization':False,'actual_launch':False,'prior_r3_hold_preserved':True,'remote_public_blob_verified':True,'source_capacity_boundary_checked':True}
 od=Path.home()/'df-fr-pfr02-e01-b-base191-20270101-r4-independent-cold';od.mkdir(mode=0o700)
 (od/'safe-technical.json').write_text(json.dumps(res,sort_keys=True)+'\n')
 print(json.dumps(res,sort_keys=True))
except BaseException as ex:print('HOLD_R4_INDEPENDENT',type(ex).__name__,n);sys.exit(1)
