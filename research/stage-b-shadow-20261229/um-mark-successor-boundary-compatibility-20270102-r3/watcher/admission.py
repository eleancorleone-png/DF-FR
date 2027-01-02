"""Future native one-boundary watcher. No actual entry from source copy.
Uses exact existing local Mark scope and existing mature bounded public GET.
"""
from pathlib import Path
import os,sys,time,json,hashlib,stat,subprocess,urllib.request,re
import watcher as W
import resident as S
H=Path.home();R=Path(__file__).resolve().parent;DEPLOY=W.WATCH_DEPLOY
OLD_MARK=H/'df-fr-um-shared-mark-funding-20270102-future-private-r2'
MARK=H/'df-fr-um-shared-mark-funding-successor-20270102-future-private-r3'
MUNIT='df-fr-um-shared-mark-funding-successor-20270102-r3.service'
MUNIT_PATH=H/'.config/systemd/user'/MUNIT
MARK_PINS={'admission.py':'28d27228f4c3b7f1acc1fa184c300c429fb8e8be64e102f35a7f0cba462d83a0','mark_shared.py':'7606ecec5bb92f21d0e751b880d1ffd3ca2dac28901b4e5d930adac14db5c2c3','resident.py':'b43147b819a29d0e93df375f8777b32377fc6bb7b0ac894444483e56e0cba878','stage_driver.py':'3e3eb4e313ff6db002745b45d926dfe2c21147e87641a55874d83aa36bd2644c'}
MUNIT_PIN='60b848ee408d2cff3de1e25a792e7d4496839f3c8ea8c894590410180d03a102'
BASE=H/'df-fr-market-scale-um-directory-single-r1-20270101-source-only/bounded.py';BASE_PIN='d9334eb1a2b404b46ca6db537a414f79a76b402f6493bcd707febe2c888b1586'
UNIT='df-fr-um-shared-funding-boundary-watcher-20270102-r3.service';UNIT_PATH=H/'.config/systemd/user'/UNIT
PY=H/'df-fr-wide-shadow-synthetic-20261229-private/readside-r1/venv/bin/python';PYTHONPATH=H/'df-fr-binance-ws-qualification-20261229-private/venv/lib/python3.12/site-packages'
AUTH_SCOPE='ONE_PREDECLARED_SHARED_MARK_BOUNDARY_FINAL_HISTORY_ONLY'
PREDECESSOR=H/'df-fr-um-shared-funding-boundary-watcher-20270102-future-private-r1'
RESOLVER=H/'df-fr-um-mark-successor-compatibility-20270102-future-private-r3/resolver.py'
RESOLVER_PIN='3b892b8abcc93f9963831d8220715d0f2bdb2af8f592c27e0e239951aefb7216'
def distinct_boundary(previous,old_mark,new_mark,lineage,boundary):
 oldcfg=old_mark['cfg'];newcfg=new_mark['cfg'];fact=previous['fact']
 need(previous['scope']=='PREDECLARED_ONE_MARK_BOUNDARY' and previous['mark_scope_id']==old_mark['mark_namespace']==lineage['predecessor_namespace'] and new_mark['mark_namespace']==lineage['successor_namespace'] and new_mark['mark_namespace']!=old_mark['mark_namespace'])
 need(fact['scope']=='UM_MARK_SCHEDULE_LOCAL_INDICATIVE_ONLY' and fact['kline_namespace']==oldcfg['kline_namespace'] and all(fact[n]==oldcfg[n]==newcfg[n] for n in ('symbol','contract_id','boot')))
 need(type(fact['next_funding_ms'])is int and type(boundary)is int and fact['next_funding_ms']<boundary)
def predecessor_proof(d,boundary):
 # Original lock only; no re-arm of same product boundary across namespaces.
 p=PREDECESSOR/'boundary-lock.private.json';t=PREDECESSOR/'watch-terminal.json';om=OLD_MARK/'mark-identity.private.json';oa=OLD_MARK/'mark-authorized.private.json';ml=MARK/'mark-lineage.private.json'
 paths=(p,t,om,oa,ml)
 records={f:private(f) for f in paths}
 old=parse(records[om]);lineage=parse(records[ml]);terminal=parse(records[t])
 need(old['mark_namespace']==hashlib.sha256(records[oa]).hexdigest() and terminal['reason']=='HOLD_BOUNDARY_WATCH_NO_RETRY' and not any(os.path.lexists(PREDECESSOR/n) for n in ('history-plan.private.json','history-response.private.json','history-receipt.private.json','final-rate-reference.private.json')))
 distinct_boundary(parse(records[p]),old,d,lineage,boundary)
 return records
def need(v):W.need(v,'WATCHER_ADMISSION')
def private(p,cap=131072):
 W.M.file_id(p);need(0<p.stat().st_size<=cap);r=p.read_bytes();need(0<len(r)<=cap);return r
def parse(raw):
 def pairs(xs):
  d=dict(xs);need(len(d)==len(xs));return d
 return json.loads(raw,object_pairs_hook=pairs)
def unit_meta(name):
 args=['systemctl','--user','show',name]
 for n in ('ActiveState','SubState','MainPID','FragmentPath','DropInPaths','NeedDaemonReload','LoadState','ExecStart','Restart','RestartForceExitStatus','NRestarts','InvocationID','RuntimeMaxUSec'):args+=['-p',n]
 z=subprocess.run(args,capture_output=True,text=True,timeout=3);need(z.returncode==0)
 return dict(line.split('=',1) for line in z.stdout.splitlines() if '=' in line)
def mark_epoch():
 q=unit_meta(MUNIT);need(q['ActiveState']=='active' and q['SubState']=='running' and int(q['MainPID'])>0 and q['FragmentPath']==str(MUNIT_PATH) and q['DropInPaths']=='' and q['NeedDaemonReload']=='no' and q['LoadState']=='loaded' and q['Restart']=='no' and q['NRestarts']=='0')
 need(q['ExecStart'].startswith(f'{{ path={PY} ; argv[]={PY} -B {MARK}/admission.py ; ignore_errors=no ; ') and q['ExecStart'].count('argv[]=')==1 and W.M.sha(MUNIT_PATH)==MUNIT_PIN)
 need(re.fullmatch('[0-9a-f]{32}',q['InvocationID']) is not None and q['InvocationID']!='0'*32)
 return {'pid':int(q['MainPID']),'invocation':q['InvocationID'],'unit_sha':MUNIT_PIN}
def watcher_unit():
 q=unit_meta(UNIT);need(q['ActiveState'] in ('active','activating') and q['MainPID']==str(os.getpid()) and q['FragmentPath']==str(UNIT_PATH) and q['DropInPaths']=='' and q['NeedDaemonReload']=='no' and q['LoadState']=='loaded' and q['Restart']=='no' and q['RestartForceExitStatus']=='' and q['RuntimeMaxUSec'] in ('1d 2min','86520s'))
 need(q['ExecStart'].startswith(f'{{ path={PY} ; argv[]={PY} -B {DEPLOY}/admission.py ; ignore_errors=no ; ') and q['ExecStart'].count('argv[]=')==1)
 return W.M.sha(UNIT_PATH)
def source_proof():
 need(R==DEPLOY and all(W.M.sha(MARK/n)==h for n,h in MARK_PINS.items()))
 # Load exact deployed pure Mark module; never its actual host or legacy data.
 mark=W.M.load(MARK/'mark_shared.py',MARK_PINS['mark_shared.py'],'watch_exact_mark_shared')
 need(mark.R==mark.DEPLOY==MARK);W.M=mark
 identity=private(MARK/'mark-identity.private.json');auth=private(MARK/'mark-authorized.private.json')
 d=parse(identity);a=parse(auth);cfg=d['cfg'];path=MARK/'lane-000/events.sqlite'
 need(d['scope']==mark.SCOPE and d['mark_namespace']==hashlib.sha256(auth).hexdigest() and d['mark_db_identity']==mark.file_id(path) and not os.path.lexists(MARK/'resident-terminal.json'))
 ep=mark_epoch();resolver=W.M.load(RESOLVER,RESOLVER_PIN,'watch_pinned_successor_compatibility');fact,proof=resolver.resolve();need(proof['mark_namespace']==d['mark_namespace'] and proof['mark_identity_sha']==hashlib.sha256(identity).hexdigest() and fact['kline_namespace']==cfg['kline_namespace'])
 need(fact['next_funding_ms']>fact['event_ms'] and a['expires_mono_ns']>time.monotonic_ns())
 return mark,d,a,path,cfg,identity,auth,ep,fact
def authorize(a,ob,now):
 need(set(a)=={'scope','observed','created_mono_ns','expires_mono_ns','expected_boundary_ms','max_requests','retries'})
 need(a['scope']==AUTH_SCOPE and a['observed']==ob and type(a['created_mono_ns'])is int and 0<=now-a['created_mono_ns']<=300*10**9 and type(a['expires_mono_ns'])is int and now<a['expires_mono_ns']<=ob['mark_lease_end_ns'] and type(a['expected_boundary_ms'])is int and a['expected_boundary_ms']>0 and type(a['max_requests'])is int and a['max_requests']==1 and type(a['retries'])is int and a['retries']==0)
def actual():
 if R!=DEPLOY:return 78
 os.umask(0o077);stage='LOCAL_SETUP'
 try:
  S.private_root(R);need(os.getuid()==1000 and Path(sys.executable)==PY and os.environ.get('PYTHONPATH')==str(PYTHONPATH) and not urllib.request.getproxies())
  fs=subprocess.run(['findmnt','-n','-o','FSTYPE','-T',str(R)],capture_output=True,text=True,timeout=3);need(fs.returncode==0 and fs.stdout.strip()=='ext4')
  stage='SOURCE_PROOF';mark,d,ma,path,cfg,identity,mauth,ep,fact=source_proof()
  a_path=R/'watch-authorized.private.json';ab=private(a_path);a=parse(ab)
  source_scope=d['mark_namespace'];claim=mark.F.digest({'mark_namespace':source_scope,'db_identity':d['mark_db_identity'],'contract_id':cfg['contract_id']})
  us=watcher_unit()
  ob={'namespace':str(R),'unit':UNIT,'unit_sha':us,'boot':cfg['boot'],'mark_identity_sha':hashlib.sha256(identity).hexdigest(),'mark_auth_sha':hashlib.sha256(mauth).hexdigest(),'mark_epoch':ep,'mark_lease_end_ns':ma['expires_mono_ns'],'local_pins':{n:mark.sha(R/n) for n in ('admission.py','watcher.py','mark_shared.py','resident.py','stage_driver.py')},'history_transport_base_sha':BASE_PIN,'window_pin':mark.WINDOW_PIN}
  predecessor=predecessor_proof(d,fact['next_funding_ms']);ob['resolver_pin']=RESOLVER_PIN;ob['predecessor_marker_pins']={str(p):hashlib.sha256(v).hexdigest() for p,v in predecessor.items()}
  authorize(a,ob,time.monotonic_ns());need(a['expected_boundary_ms']==fact['next_funding_ms'])
  stage='RESERVATION_ROOT';reservations=MARK/'funding-reservations'
  try:reservations.mkdir(mode=0o700)
  except FileExistsError:pass
  mark.root_private(reservations);rid=reservations.stat()
  key=mark.F.digest({'source_scope_id':source_scope,'contract_id':cfg['contract_id'],'symbol':cfg['symbol'],'boundary_ms':a['expected_boundary_ms']})
  need(not os.path.lexists(reservations/(key+'.attempt.private.json')))
  m,strict=mark.pinned_mark(MARK,path.parent,cfg)
  # Exact existing public bounded GET implementation; only the predeclared
  # official URL is installed as its temporary endpoint, no alternate route.
  b=mark.load(BASE,BASE_PIN,'watch_pinned_public_history_transport')
  _,q,_,_,snap,_,_=b.ready_tools()
  def guard():
   need(private(a_path)==ab and private(MARK/'mark-identity.private.json')==identity and private(MARK/'mark-authorized.private.json')==mauth and mark.file_id(path)==d['mark_db_identity'] and mark_epoch()==ep)
   need(all(private(p)==v for p,v in predecessor.items()))
   now=time.monotonic_ns();need(now<a['expires_mono_ns'] and not urllib.request.getproxies() and watcher_unit()==us and not os.path.lexists(MARK/'resident-terminal.json'))
   st=reservations.stat();need(reservations.resolve()==reservations and (st.st_dev,st.st_ino)==(rid.st_dev,rid.st_ino))
  def capture(plan):
   guard();need(plan['request_reservation_key']==key and plan['method']=='GET' and plan['url'].startswith(mark.F.HISTORY_GET+'?') and os.path.lexists(reservations/(key+'.attempt.private.json')))
   q.UM_GET=q.CM_GET=plan['url'];q.MAX_BYTES=mark.F.MAX_HISTORY_BYTES;q.MAX_SECONDS=25
   start=time.monotonic_ns();need(plan['earliest_request_ns']<=start<plan['expires_ns'] and start+25*10**9<plan['expires_ns'])
   raw,rx,_=q.exact_fetch(snap,plan['url']);need(0<=rx-start<=25*10**9)
   return raw,start,rx
  stage='WATCH';result=W.watch(root=R,path=path,scope=mark.SCOPE,cfg=cfg,m=m,mark_scope_id=source_scope,lane_claim_id=claim,prior_scope='LEGACY_BOUNDED_FUNDING_SOURCE_SCOPE_R2',prior_symbol='SOLUSDT',expected_boundary=a['expected_boundary_ms'],reservations=reservations,clock=time,guard=guard,capture=capture,strict=lambda raw:strict(raw.decode('utf8')))
  return 0 if result=='FINAL_REGULAR_REFERENCE_ONLY' else 78
 except Exception:print('FUNDING_WATCHER_HOLD_'+stage,file=sys.stderr);return 78
if __name__=='__main__':raise SystemExit(actual())
