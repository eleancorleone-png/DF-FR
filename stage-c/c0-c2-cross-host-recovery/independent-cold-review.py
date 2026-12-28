import os,sys,json,hashlib,zipfile,io,csv,base64,sqlite3
from pathlib import Path
from datetime import datetime
from collections import Counter
p=Path(sys.argv[1]); inp=Path(sys.argv[2]); n=0
def eq(a,b):
 global n
 n+=1
 assert a==b,(n,a,b)
def sha(b):return hashlib.sha256(b).hexdigest()
def dig(p):return sha(p.read_bytes())
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def rh(b):return 'sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).rstrip(b'=').decode()
eq(os.getuid(),1000);eq(sys.version_info[:2],(3,12));eq('microsoft' in os.uname().release.lower(),True)
eq(p.stat().st_mode&0o777,0o700);eq(inp.stat().st_mode&0o777,0o700)
wname='df_fr_c_observe_evidence-0.1.0-py3-none-any.whl'; dbpin='af3c87efd0bfa825073868f2aa5346653253a374bfd20b52ddf90a3218ede0b2'
for file,size,h,nmem,member,selected in [('DF-FR-C0-readonly-install-private-evidence-20261228.zip',63580,'3e02fc16ce425d6e5ea383c44bcfbe13f5710be8347d66e3c8b61ff777e78dac',55,'actual-run/wheelhouse/'+wname,wname),('C2-C5-local-observation-evidence-20261228.zip',102527,'0541196f459f9327add79b7771c5a30cfbbe2bc22b2c891eb8309f2551dd9a89',87,'actual-run/display.sqlite','display.sqlite')]:
 f=inp/file;eq(f.stat().st_size,size);eq(dig(f),h);eq(f.stat().st_mode&0o777,0o600);eq(os.getxattr(f,'user.library-file-version'),b'0');eq(len(os.getxattr(f,'user.library-file-id'))>0,True)
 with zipfile.ZipFile(f) as z:
  eq(len(z.infolist()),nmem);eq(len(set(z.namelist())),nmem);eq(z.testzip(),None);eq(z.read(member),(p/selected).read_bytes())
 eq(dig(f),h)
eq(dig(p/'actual.json'),'137ab08c582b08377e77ab3fee82f52f9e1cdeecb336368586df61db84352112');eq((p/'actual.json').read_bytes(),(inp/'actual-root.stdout').read_bytes());eq((inp/'actual-root.stderr').read_bytes(),b'')
a=json.loads((p/'actual.json').read_bytes());eq(len(a['checks']),18);eq(len(a['calls']),5);eq(Counter(x['exit'] for x in a['calls']),{0:5})
eq(a['status'],'PASS_SCOPED_CROSS_HOST_ARTIFICIAL_READ_ONLY_RECOVERY')
for k,v in {'new_lifecycle_runs':0,'new_receiver_runs':0,'rebuilds':0,'production_HA':'NOT_RUN','actual_C5_feedback':'NOT_RUN','real_orders':0,'real_funds':False,'real_execution_authorized':False,'live_service':False}.items():eq(a[k],v)
for c in a['calls']:
 label=c['label'];eq(json.loads((p/(label+'.receipt')).read_bytes()),c)
 for ext in ['stdout','stderr']:
  raw=(p/(label+'.'+ext)).read_bytes();eq(len(raw),c[ext+'_bytes']);eq(sha(raw),c[ext+'_sha256'])
  if ext=='stderr':eq(raw,b'')
for k,label in [('identity','identity'),('current_status','status'),('history','archive')]:eq(a[k],json.loads((p/(label+'.stdout')).read_bytes()))
w=p/wname;eq(w.stat().st_size,12365);eq(dig(w),'dcca5d210a1b980768dc3745cf457e0ba9176b6d2977a51a84283ec419690283')
s=p/'venv/lib/python3.12/site-packages';dist='df_fr_c_observe_evidence-0.1.0.dist-info'
with zipfile.ZipFile(w) as z:
 eq(len(z.infolist()),10);eq(z.testzip(),None)
 rec=list(csv.reader(io.StringIO(z.read(dist+'/RECORD').decode())));eq(set(r[0] for r in rec),set(z.namelist()))
 for name,h,size in rec:
  b=z.read(name)
  if name.endswith('/RECORD'):eq((h,size),('',''));continue
  eq(rh(b),h);eq(len(b),int(size));eq((s/name).read_bytes(),b)
 for name,h,size in csv.reader(io.StringIO((s/dist/'RECORD').read_text())):
  if h:
   b=(s/name).read_bytes();eq(rh(b),h);eq(len(b),int(size))
 eq('Requires-Dist:' in z.read(dist+'/METADATA').decode(),False)
 eq('df_fr_c_observe_evidence.entry:main' in z.read(dist+'/entry_points.txt').decode(),True)
 for name,h in a['identity']['source_pins'].items():eq(sha(z.read('df_fr_c_observe_evidence/'+name)),h)
eq((p/'venv/bin/df-fr-c-observe-evidence').is_symlink(),False)
eq(str(p/'venv/bin/python') in (p/'venv/bin/df-fr-c-observe-evidence').read_text(),True)
eq((s/'pip').exists(),False)
f=p/'display.sqlite';eq(dig(f),dbpin);eq(f.stat().st_mode&0o777,0o600);eq(any(Path(str(f)+ext).exists() for ext in ('-wal','-shm','-journal')),False)
c=sqlite3.connect(f.as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=on');eq(c.execute('pragma integrity_check').fetchall(),[('ok',)])
eq(c.execute("select name from sqlite_master where type='table' order by name").fetchall(),[('display_binding',),('display_snapshots',)])
eq(c.execute('select singleton,lineage,epoch,origin from display_binding').fetchall(),[(1,'e15cc950cdd393b0254e49e7a3dc07d066195cbd690fe0019184a2a67384e603',1,'C_LOCAL_OBSERVATION_ONLY')])
rr=c.execute('select * from display_snapshots order by revision').fetchall();eq(len(rr),3)
sp=json.loads((s/'df_fr_c_observe_evidence/source-pins.json').read_text())['snapshot_pins']
for i,(rev,body,h,ch,source,received) in enumerate(rr):
 e=json.loads(body);eq(canonical(e).decode(),body);eq(sha(canonical(e)),h);eq(sha(canonical(e['content'])),ch);eq(e['content_sha256'],ch);eq(e['revision'],rev);eq(rev,i+1)
 eq(int(datetime.fromisoformat(e['source_read_at'].replace('Z','+00:00')).timestamp()*1000),source);eq(0<=received-source<=60000,True)
 r=a['history']['history'][i];key=['unknown-waiting','unknown-postcommit','unknown-final'][i]
 for k,v in {'revision':rev,'historical_selector':key,'observer_read_ms':source,'received_ms':received,'source_currentness':'UNKNOWN','source_fact_time':'UNKNOWN','combined_account':False,'new_risk_authorized':False,'real_execution_authorized':False,'real_orders':0}.items():eq(r[k],v)
 for sub,k in [('pool','pool-final'),('unknown',key)]:
  sm=e['content']['samples'][sub];ev=sm['evidence'];eq(sha(canonical(ev)),sm['evidence_sha256']);eq(sm['evidence_sha256'],sp[k]['evidence_sha256']);eq(ev['source_db_sha256'],sp[k]['db_sha256']);eq(ev['summary'],sp[k]['summary']);eq(r[sub]['source_db_sha256'],sp[k]['db_sha256']);eq(r[sub]['evidence_sha256'],sp[k]['evidence_sha256'])
 eq(r['pool']['reserve_paper_ticks'],78);eq(r['pool']['state'],'HOLD_EXTERNAL_UNKNOWN');eq(r['unknown']['reserve_paper_ticks'],[78,26,0][i]);eq(r['unknown']['remaining_coupon_ticks'],[3,1,0][i]);eq(r['unknown']['holding_coupon_ticks'],[0,2,2][i])
c.close();eq(dig(f),dbpin)
cur=a['current_status'];eq(cur['displayed_ms']-rr[-1][-2]>60000,True);eq(cur['displayed_ms']-rr[-1][-1]>60000,True);eq(cur['rows'],[]);eq(cur['status'],'UNKNOWN');eq(cur['reason'],'EXPIRED')
eq(a['history']['current_rows'],[]);eq(a['history']['status'],'ARCHIVED_HISTORICAL_EVIDENCE_NOT_CURRENT')
for r in [cur,a['history']]:
 for k,v in {'controls':'READ_ONLY','combined_account':False,'owner_identity_verified':False,'live_service':False,'real_execution_authorized':False,'real_funds':False,'real_orders':0,'actual_C5_feedback':'NOT_RUN','source_fact_time':'UNKNOWN','source_currentness':'UNKNOWN','database_unchanged':True}.items():eq(r[k],v)
print(json.dumps({'checks':n,'failures':0,'status':'PASS_SCOPED','source_age_ms':cur['displayed_ms']-rr[-1][-2],'received_age_ms':cur['displayed_ms']-rr[-1][-1],'actual_process_receipts':5,'wheel_members':10,'archive_members_crc_verified':142,'historical_revisions':3},sort_keys=True))
