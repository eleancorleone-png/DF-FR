import binding as b
import tempfile,sqlite3,os,copy,time
from pathlib import Path
NS=b.NS;cn=100*NS;cut=cn+160*60*NS+10;gen=1;seg=1
l={'old_db_identity':[1,1],'new_db_identity':[1,2],'namespace':'b'*64,'boot':'boot','source':b.SOURCE}
c={'source_db_identity':[1,1],'namespace':'a'*64,'boot':'boot','last_exposure':{'open_ms':1},'cold_complete_mono_ns':NS}
epoch={'boot':'boot','start_mono_ns':cn-NS};bind={'scope':b.SCOPE,'source':b.SOURCE}
r={'generation':gen,'segment':seg,'first60_seq':60,'first60_open_ms':3600000,'first60_receive_ns':cn+60*60*NS,'first60_witness_ns':cn+60*60*NS+1,'readiness_cut_ns':cn+60*60*NS+2,'lease_end_ns':cn+b.SOURCE_LEASE*NS}
checks=0
def refused(f):
 global checks
 try:f()
 except ValueError:checks+=1
 else:raise AssertionError('false accept')
with tempfile.TemporaryDirectory() as tmp:
 path=Path(tmp)/'fixture.sqlite';db=sqlite3.connect(path);os.chmod(path,0o600)
 db.executescript('PRAGMA journal_mode=DELETE;PRAGMA synchronous=FULL;PRAGMA application_id=1145459274;PRAGMA user_version=1;CREATE TABLE meta(singleton INTEGER,scope TEXT,source TEXT,capacity INTEGER);CREATE TABLE sessions(generation INTEGER,state TEXT,connected_mono INTEGER);CREATE TABLE segments(generation INTEGER,segment INTEGER,state TEXT,last_index INTEGER);CREATE TABLE observations(seq INTEGER,open_ms INTEGER,event_ms INTEGER,generation INTEGER,segment INTEGER,record_index INTEGER,received_mono INTEGER,bar BLOB,envelope BLOB,receipt BLOB,witness_mono INTEGER);CREATE TABLE writer_probe(n INTEGER);INSERT INTO writer_probe VALUES(0);')
 db.execute(f'PRAGMA application_id={0x4446524a}')
 db.execute('INSERT INTO meta VALUES(1,?,?,100000)',(b.SCOPE,b.SOURCE));db.execute('INSERT INTO sessions VALUES(1,"ACTIVE",?)',(cn,));db.execute('INSERT INTO segments VALUES(1,1,"ACTIVE",160)')
 for i in range(1,161):
  db.execute('INSERT INTO observations VALUES(?,?,?,?,?,?,?,?,?,?,?)',(i,i*60000,i*60000+59999,1,1,i,cn+i*60*NS,b'x',b'y',b'z',cn+i*60*NS+1))
 db.commit();db.close();called=[]
 def check(row,bind,g,s,local):
  called.append(local)
  if len(called)==1:
   # Must be able to commit while parser is executing; DELETE journal would
   # block a writer if source reader transaction still held.
   writer=sqlite3.connect(path,timeout=.1);writer.execute('UPDATE writer_probe SET n=1');writer.commit();writer.close()
  return {'source_index':row[5],'seq':row[0],'witness':row[-1],'event':{'source':b.SOURCE,'session_id':b.session(l,g,s),'open_ms':row[1],'received_mono_ns':row[6],'record_index':local}}
 snap=b.snapshot(path,bind,epoch,None,cut,None,check,lambda *_:None,r)
 assert called==list(range(1,51));checks+=1
 assert b.geometry(c,epoch,bind,snap,cut,l,r,cn,160)==r['lease_end_ns'];checks+=1
 with sqlite3.connect(path) as db:assert db.execute('SELECT n FROM writer_probe').fetchone()==(1,)
 checks+=1
 # Old database local seq is never compared; predecessor identity and open clock remain checked.
 c['last_exposure']['seq']=1240
 assert b.geometry(c,epoch,bind,snap,cut,l,r,cn,160)==r['lease_end_ns'];checks+=1
 # Require exactly 50 fresh post-ready rows; ensure pre-payload rejection before parser.
 bad=copy.deepcopy(r);bad['readiness_cut_ns']=snap['rows'][0]['event']['received_mono_ns']
 before=len(called);refused(lambda:b.snapshot(path,bind,epoch,None,cut,None,check,lambda *_:None,bad));assert len(called)==before
 for change in ('same_db','same_namespace','short_lease','short_capacity','stale_row','gap'):
  cc,ss,ll,rr=copy.deepcopy(c),copy.deepcopy(snap),copy.deepcopy(l),copy.deepcopy(r);total=160;now=cut
  if change=='same_db':ll['new_db_identity']=ll['old_db_identity']
  if change=='same_namespace':ll['namespace']=cc['namespace']
  if change=='short_lease':now=rr['lease_end_ns']-(b.RUNWAY*NS)+1
  if change=='short_capacity':total=240;ss['next_source_index']=241;ss['rows'][-1]['source_index']=240
  if change=='stale_row':ss['rows'][0]['event']['received_mono_ns']=rr['readiness_cut_ns']
  if change=='gap':ss['rows'][20]['seq']+=1
  refused(lambda:b.geometry(cc,epoch,bind,ss,now,ll,rr,cn,total))
 p={'status':'GO_METADATA_ONLY','scope':'DISTINCT_RISK60_POST_INDEPENDENT_FIRST60','namespace':l['namespace'],'db_identity':l['new_db_identity'],'source_epoch':epoch,'generation':1,'segment':1,'fresh50':50,'last_index':160,'remaining_rows':140,'lease_end_ns':r['lease_end_ns'],'checked_ns':cut,'source_payload_reads':0,'new_requests':0}
 b.validate_admission(p,p,r);checks+=1
 q=copy.deepcopy(p);q['remaining_rows']=61;refused(lambda:b.validate_admission(p,q,r))
 q=copy.deepcopy(p);q['db_identity']=[1,1];refused(lambda:b.validate_admission(p,q,r))
print('synthetic custody, distinct proof, geometry, admission and negatives PASS',checks)
