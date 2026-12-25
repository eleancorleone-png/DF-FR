import tempfile,os,sys,json,sqlite3,subprocess,shutil,importlib.util,hashlib
from pathlib import Path
from datetime import datetime,timezone,timedelta
P=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('store',P/'store.py');s=importlib.util.module_from_spec(sp);sp.loader.exec_module(s)
checks={}
def yes(k,x):
 checks[k]=bool(x)
 if not x:raise AssertionError(k)
def reject(k,fn,reason):
 try:fn()
 except ValueError as e:yes(k,str(e)==reason)
 else:raise AssertionError(k+' accepted')
def cmd(p,mode,*args):
 return subprocess.run([sys.executable,'-I','-B',str(P/'store.py'),mode,str(p),*args],capture_output=True,text=True)
def fill(p,ids):
 for id in ids:yes('commit_'+p.name+id,s.ingest_fixed(p,id)=='COMMITTED')
with tempfile.TemporaryDirectory(prefix='d3-') as td:
 d=Path(td);d.chmod(0o700)
 p=d/'a.sqlite';s.init(p)
 ids=['ARCHIVE_PRE','ARCHIVE_POST','REST_DEFAULT','REST_MICROS'];fill(p,ids)
 a=s.inspect(p)
 yes('counts', (a['source_manifest_count'],a['source_observation_count'],a['distinct_canonical_bar_count'])==(4,8,4))
 yes('distinct_source_units',a['sources']==dict(zip(ids,['ms','us','ms','us'])))
 # Independent datetime and original data comparison, rather than adapter-generated source manifests.
 zero=datetime(1970,1,1,tzinfo=timezone.utc);pre=datetime(2024,12,31,23,58,tzinfo=timezone.utc)
 expected=[(pre+timedelta(minutes=i)-zero)//timedelta(microseconds=1) for i in range(4)]
 yes('independent_canonical_timestamps',[x['open_us'] for x in a['bars']]==expected)
 yes('exclusive_end_and_unknown_availability',all(x['end_exclusive_us']==t+60_000_000 and x['available_us'] is None for t,x in zip(expected,a['bars'])))
 yes('fixed_value_fields',all(x['values']==['10','12','9','11','3','30',7,'1','10'] for x in a['bars']))
 db=sqlite3.connect(p)
 actual=db.execute('select open_us,count(*) from observations group by open_us order by open_us').fetchall()
 yes('lineage_nonadditivity',actual==list(zip(expected,[1,1,3,3])))
 yes('all_source_raw_payloads',all(json.loads(v)==s.n.FIXTURES[id][1] for id,v in db.execute('select fixture,raw from source')))
 db.close()
 rev=d/'b.sqlite';s.init(rev);fill(rev,list(reversed(ids)))
 yes('reverse_same_logical',s.inspect(rev)==a)
 for id in ids:yes('replay_'+id,s.ingest_fixed(p,id)=='REPLAY')
 yes('replay_unchanged',s.inspect(p)==a)
 x=cmd(p,'read');yes('fresh_ro_read',x.returncode==0 and json.loads(x.stdout)==a)
 # Independent no-body read rejection; corruption never in original.
 corrupt=d/'corrupt.sqlite';shutil.copyfile(p,corrupt);corrupt.chmod(0o600)
 with sqlite3.connect(corrupt) as db:db.execute('delete from observations where fixture=? and ordinal=0',('REST_DEFAULT',))
 x=cmd(corrupt,'read');yes('tampered_observation_no_body',x.returncode!=0 and json.loads(x.stdout)=={'status':'HOLD','reason':'READ_OR_BOUNDARY'})
 corrupt2=d/'corrupt2.sqlite';shutil.copyfile(p,corrupt2);corrupt2.chmod(0o600)
 with sqlite3.connect(corrupt2) as db:db.execute('update source set raw=? where fixture=?',(b'[]','ARCHIVE_POST'))
 x=cmd(corrupt2,'read');yes('tampered_source_no_body',x.returncode!=0 and json.loads(x.stdout)=={'status':'HOLD','reason':'READ_OR_BOUNDARY'})
 # Actual process crash during batch, then replay without duplicate.
 z=d/'crash.sqlite';s.init(z);yes('seed_pre',s.ingest_fixed(z,'ARCHIVE_PRE')=='COMMITTED');seed=s.inspect(z)
 x=cmd(z,'fixed-crash','ARCHIVE_POST','before');yes('exit_before_commit',x.returncode==76);yes('rollback_entire_batch',s.inspect(z)==seed)
 x=cmd(z,'fixed-crash','ARCHIVE_POST','after');yes('exit_after_commit',x.returncode==77)
 yes('committed_after_exit',s.inspect(z)['source_observation_count']==4)
 yes('replay_after_exit',s.ingest_fixed(z,'ARCHIVE_POST')=='REPLAY')
 fill(z,['REST_DEFAULT','REST_MICROS']);yes('recovered_exact',s.inspect(z)==a)
 m,r=s.n.FIXTURES['ARCHIVE_POST'];bad=[x.copy() for x in r];bad[0][0]+=1000
 reject('changed_raw',lambda:s.ingest(p,m,bad),'PAYLOAD_BIND')
 reject('changed_manifest',lambda:s.ingest(p,dict(m,rows_sha256='0'*64),r),'MANIFEST_BIND')
 # Genuine incomplete/gapped/reordered synthetic source mutations cannot reuse pinned manifest.
 reject('missing_row',lambda:s.ingest(p,m,r[:-1]),'PAYLOAD_BIND')
 reject('reordered_rows',lambda:s.ingest(p,m,list(reversed(r))),'PAYLOAD_BIND')
 reject('wrong_source',lambda:s.ingest(p,m,s.n.FIXTURES['REST_DEFAULT'][1]),'PAYLOAD_BIND')
 yes('invalid_inputs_unchanged',s.inspect(p)==a)
 # Direct deterministic canonical insert helper diagnostic, not an alternate live ingestion path.
 q=s.connect(p)
 try:
  q.execute('begin immediate')
  badbar=dict(a['bars'][0],values=['CONFLICT'])
  reject('immutable_canonical_conflict',lambda:s.put_bar(q,badbar),'BAR_CONFLICT')
  q.rollback()
 finally:q.close()
 yes('conflict_unchanged',s.inspect(p)==a)
 try:s.init(p)
 except FileExistsError:yes('exclusive_db_no_overwrite',s.inspect(p)==a)
 else:raise AssertionError('overwrite')
 print(json.dumps({'status':'PASS_SCOPED_SYNTHETIC_MIXED_SOURCE_STORAGE','checks':checks,'count':len(checks),'report':a,'actual_market_requests':0,'formal_M1_M6_M9_G2':'HOLD'},sort_keys=True))
