"""Fixed existing contract v0.1/v0.2 equivalence and new archive origin refusals."""
import importlib.util,pathlib,sqlite3,sys,json
import sync_contract as current
old_module,raw056,raw059,rawpost=map(pathlib.Path,sys.argv[1:5])
spec=importlib.util.spec_from_file_location('fixed_prior',old_module);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
checks=0
for raw in (raw056.read_bytes(),raw059.read_bytes()):
 a=old.from_projection(raw,'c'*64,1,1);b=current.from_projection(raw,'c'*64,1,1)
 assert a==b and old._check_envelope(a)==current._check_envelope(b);checks+=1
 assert current.validate_content(b['content'],b['runtime_version'])==old.validate_content(a['content'],a['runtime_version']);checks+=1
post=current.from_projection(rawpost.read_bytes(),'b'*64,1,1)
assert current._check_envelope(post)==current.RUNTIME_VERSION_POST;checks+=1
for raw in (rawpost.read_bytes()+b' ',):
 try:current.from_projection(raw,'b'*64,1,1)
 except ValueError:checks+=1
 else:raise AssertionError('modified fixed post source accepted')
with sqlite3.connect(':memory:') as db:
 current.initialize(db,'b'*64,1,'LOCAL_FIXTURE_ONLY')
 try:current.put(db,post,current.stamp(post['source_read_at'])+1)
 except ValueError:checks+=1
 else:raise AssertionError('post accepted as local recent fixture')
 assert db.execute('SELECT count(*) FROM display_snapshots').fetchone()==(0,);checks+=1
print(json.dumps({'status':'PASS_SCOPED_OLD_DEFAULT_AND_POST1_ARCHIVE_ONLY','checks':checks,'old_v01_exact':True,'old_v02_exact':True,'post_modified_source_refused':True,'post_local_fixture_origin_refused':True,'no_old_db_opened':True,'no_producer_rerun':True},sort_keys=True))
