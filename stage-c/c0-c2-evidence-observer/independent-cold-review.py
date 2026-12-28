import sys, json, hashlib, zipfile, csv, io, base64, sqlite3, tomllib
from pathlib import Path
from collections import Counter
from datetime import datetime
root=Path(sys.argv[1]); dbpath=Path(sys.argv[2]); p=root/'actual-run'
pins=json.loads('''{"README.md":"dcd5814835ce320af898e86ea8b60d402c504857f240374d0daeda15b6445569","package/pyproject.toml":"0810ec35447450d7708b85f5b440761e5927d466ce524451e215b22bb680da1b","package/src/df_fr_c_observe_evidence/__init__.py":"14b77135bc073fdeb1237b9a9839a6a22ce02d1f71d7f9169b627836b195e7cb","package/src/df_fr_c_observe_evidence/c_profile.py":"7dfcdc6711ea695729e5864ee194ec07e9eaf2c2b87fd3e7dcfa7fd70e0d9546","package/src/df_fr_c_observe_evidence/entry.py":"a0ac49aa5eb3d9e3b0d19bcc1a67b698c4610b6430251183f0fa8c31a462edb6","package/src/df_fr_c_observe_evidence/source-pins.json":"51f84359cbfe50f8dfb2400038fd53094ef2c34dea1cf8c82ead326c77f81fe6","package/src/df_fr_c_observe_evidence/sync_contract.py":"8d0c8eaa32456bfb569d39496450749aa2665885414f49ffda70fdcc0b53d764","pre-main-protocol.json":"3f4fd95a10407f5edbdaf285f54572edd63a1f361675f3f776a14527f868ee90","test_installed.py":"07323321e0daf8d5dd520bf6d825f88d749c1cfb9c8097e6410eacaa2154607b"}''')
n=0
def eq(a,b):
 global n
 n+=1
 assert a==b,(n,a,b)
def sha(b):return hashlib.sha256(b).hexdigest()
def dig(p):return sha(p.read_bytes())
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def rh(b):return 'sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).rstrip(b'=').decode()
for k,h in pins.items():eq(dig(root/'candidate'/k),h)
a=json.loads((root/'actual.stdout').read_bytes())
eq(dig(root/'actual.stdout'),'26202ec6b5f45a2242e4022ce606d9889970abfd285f680eab92dafd964160e5')
eq((root/'actual.stdout').read_bytes(),(p/'actual.json').read_bytes());eq((root/'actual.stderr').read_bytes(),b'')
eq(a['check_count'],19);eq(len(a['checks']),19);eq(len(a['calls']),9);eq(Counter(x['exit'] for x in a['calls']),{0:7,2:2})
eq(a['status'],'PASS_SCOPED_C0_INSTALLED_READ_ONLY_EVIDENCE')
for k,v in {'new_fees':False,'new_lifecycle_runs':0,'new_receiver_runs':0,'real_execution_authorized':False,'real_funds':False,'real_orders':0,'actual_C5_feedback':'NOT_RUN','source_unchanged':True,'database_unchanged':True}.items():eq(a[k],v)
for c in a['calls']:
 label=c['label'];eq(json.loads((p/(label+'.receipt')).read_bytes()),c)
 for ext in ['stdout','stderr']:
  b=(p/(label+'.'+ext)).read_bytes();eq(len(b),c[ext+'_bytes']);eq(sha(b),c[ext+'_sha256'])
  if ext=='stderr':
   if label in ['offline-wheel','offline-install']:eq('cache' in b.decode().lower() and 'disabled' in b.decode().lower(),True)
   else:eq(b,b'')
for key,label in [('identity','installed-identity'),('history','installed-history'),('current_status','installed-current-status')]:eq(a[key],json.loads((p/(label+'.stdout')).read_bytes()))
eq((p/'installed-history.stdout').read_bytes(),(p/'installed-history-reopen.stdout').read_bytes())
for label,reason in [('wrong-pin','EXPECTED_SNAPSHOT_PIN'),('missing-db','READ_ONLY_EVIDENCE_UNAVAILABLE')]:
 r=json.loads((p/(label+'.stdout')).read_bytes())
 eq(r,{'status':'HOLD','reason':reason,'rows':[],'source_currentness':'UNKNOWN','real_execution_authorized':False,'real_orders':0})
w=next((p/'wheelhouse').glob('*.whl'));eq(dig(w),'dcca5d210a1b980768dc3745cf457e0ba9176b6d2977a51a84283ec419690283');eq(w.stat().st_size,12365)
s=p/'venv/lib/python3.12/site-packages';dist='df_fr_c_observe_evidence-0.1.0.dist-info'
with zipfile.ZipFile(w) as z:
 eq(len(z.infolist()),10);eq(z.testzip(),None);names=set(z.namelist())
 rec=list(csv.reader(io.StringIO(z.read(dist+'/RECORD').decode())))
 eq(set(row[0] for row in rec),names);eq(len(rec),len(names))
 for name,h,size in rec:
  b=z.read(name)
  if name==dist+'/RECORD':eq((h,size),('',''));continue
  eq(rh(b),h);eq(len(b),int(size));eq(b,(s/name).read_bytes())
  if name.startswith('df_fr_c_observe_evidence/'):
   eq(b,(root/'candidate/package/src'/name).read_bytes());eq(sha(b),a['wheel']['source_files'][name])
 meta=z.read(dist+'/METADATA').decode();eq('Requires-Dist:' in meta,False);eq('Version: 0.1.0' in meta,True)
 eq(z.read(dist+'/entry_points.txt').decode().strip(),'[console_scripts]\ndf-fr-c-observe-evidence = df_fr_c_observe_evidence.entry:main')
 installed=list(csv.reader(io.StringIO((s/dist/'RECORD').read_text())))
 for name,h,size in installed:
  if h:
   b=(s/name).read_bytes();eq(rh(b),h);eq(len(b),int(size))
  elif name.endswith('.pyc'):eq((s/name).is_file(),True)
 eq(set(name for name,_,_ in installed if name.startswith('df_fr_c_observe_evidence/') and not name.endswith('.pyc')),set(a['wheel']['source_files']))
 launcher=(p/'venv/bin/df-fr-c-observe-evidence').read_text()
 eq('df_fr_c_observe_evidence.entry import main' in launcher,True)
 eq(str(p/'venv/bin/python') in launcher,True)
dbpin='af3c87efd0bfa825073868f2aa5346653253a374bfd20b52ddf90a3218ede0b2'
eq(dig(dbpath),dbpin);eq(dbpath.stat().st_mode&0o777,0o600)
c=sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=on')
eq(c.execute('pragma integrity_check').fetchall(),[('ok',)])
eq(c.execute("select name from sqlite_master where type='table' order by name").fetchall(),[('display_binding',),('display_snapshots',)])
eq(c.execute('select singleton,lineage,epoch,origin from display_binding').fetchall(),[(1,'e15cc950cdd393b0254e49e7a3dc07d066195cbd690fe0019184a2a67384e603',1,'C_LOCAL_OBSERVATION_ONLY')])
sp=json.loads((root/'candidate/package/src/df_fr_c_observe_evidence/source-pins.json').read_text())['snapshot_pins']
rows=c.execute('select * from display_snapshots order by revision').fetchall();eq(len(rows),3)
eq(a['history']['current_rows'],[]);eq(a['history']['status'],'ARCHIVED_HISTORICAL_EVIDENCE_NOT_CURRENT')
for i,(rev,body,h,ch,source,received) in enumerate(rows):
 e=json.loads(body);eq(canonical(e).decode(),body);eq(sha(canonical(e)),h);eq(sha(canonical(e['content'])),ch);eq(e['content_sha256'],ch);eq(rev,i+1);eq(e['revision'],rev)
 eq(int(datetime.fromisoformat(e['source_read_at'].replace('Z','+00:00')).timestamp()*1000),source);eq(0<=received-source<=60000,True)
 r=a['history']['history'][i];key=['unknown-waiting','unknown-postcommit','unknown-final'][i]
 for k,v in {'revision':rev,'historical_selector':key,'observer_read_ms':source,'received_ms':received,'source_fact_time':'UNKNOWN','source_currentness':'UNKNOWN','combined_account':False,'real_execution_authorized':False,'real_orders':0,'new_risk_authorized':False}.items():eq(r[k],v)
 for sub,k in [('pool','pool-final'),('unknown',key)]:
  sm=e['content']['samples'][sub];ev=sm['evidence'];eq(sha(canonical(ev)),sm['evidence_sha256']);eq(sm['evidence_sha256'],sp[k]['evidence_sha256']);eq(ev['source_db_sha256'],sp[k]['db_sha256']);eq(ev['summary'],sp[k]['summary']);eq(r[sub]['source_db_sha256'],sp[k]['db_sha256']);eq(r[sub]['evidence_sha256'],sp[k]['evidence_sha256'])
 eq(r['pool']['reserve_paper_ticks'],78);eq(r['pool']['state'],'HOLD_EXTERNAL_UNKNOWN');eq(r['pool']['unresolved_external'],True)
 eq(r['unknown']['reserve_paper_ticks'],[78,26,0][i]);eq(r['unknown']['remaining_coupon_ticks'],[3,1,0][i]);eq(r['unknown']['holding_coupon_ticks'],[0,2,2][i]);eq(r['unknown']['unresolved'],[True,True,False][i])
c.close();eq(dig(dbpath),dbpin)
cur=a['current_status'];eq(cur['displayed_ms']-rows[-1][-2]>60000,True);eq(cur['displayed_ms']-rows[-1][-1]>60000,True);eq(cur['status'],'UNKNOWN');eq(cur['reason'],'EXPIRED');eq(cur['rows'],[])
for r in [cur,a['history']]:
 for k,v in {'controls':'READ_ONLY','combined_account':False,'owner_identity_verified':False,'live_service':False,'real_execution_authorized':False,'real_orders':0,'real_funds':False,'actual_C5_feedback':'NOT_RUN','source_fact_time':'UNKNOWN','source_currentness':'UNKNOWN','receiver_sha256':dbpin,'database_unchanged':True}.items():eq(r[k],v)
print(json.dumps({'status':'PASS_SCOPED','checks':n,'failures':0,'wheel_members':10,'actual_process_receipts':9,'historical_revisions':3,'expired_source_age_ms':cur['displayed_ms']-rows[-1][-2],'expired_received_age_ms':cur['displayed_ms']-rows[-1][-1],'no_new_execution':True},sort_keys=True))
