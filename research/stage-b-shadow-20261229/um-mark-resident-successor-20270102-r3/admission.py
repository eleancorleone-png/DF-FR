"""Controlled same-route successor to sealed Mark R2, never funding GET.
Source-only directory rejects actual launch. Exact existing active R3 Kline
identity lineage is the source-acquisition authority; live Kline is not a transport prerequisite.
"""
from pathlib import Path
import os,sys,time,json,ssl,stat,hashlib,urllib.request,subprocess,re,fcntl
import mark_shared as M
import resident as S
import stage_driver as C
H=Path.home();R=Path(__file__).resolve().parent;DEPLOY=M.DEPLOY
UNIT='df-fr-um-shared-mark-funding-successor-20270102-r3.service';UNIT_PATH=H/'.config/systemd/user'/UNIT
KLINE=H/'df-fr-um-shared-resident-20270102-future-private-r3';KUNIT='df-fr-um-shared-resident-20270102-r3.service';KUNIT_PATH=H/'.config/systemd/user'/KUNIT
KDIR=H/'df-fr-market-scale-um-shared-resident-directory-20270102-private-r3'
KLINE_PINS={'admission.py':'96c8b1f46f5afa72ebb2d00d604c3b290e08f513cd929e251302c7a7647f097b','shared_um.py':'0fad5f7846b5416def7d754a676b62040e63cc88491e61acd55e46e327118df9','resident.py':'5e9b16a73758ded559f869fad1156d02a2c4ce91db2ca5952c0ca81ad95cdbd2','stage_driver.py':'5a226b76cd5f834b0e68f3e092e71438484ad1f0ea6ac5bd0fb8c1cd22fe4059'}
KUNIT_PIN='8db29d867ae77c005665da01b933813d49bc29bf1945d14351bc76e75eebc627'
FENCE_ROOT=H/'df-fr-um-shared-mark-fences'
PY=H/'df-fr-wide-shadow-synthetic-20261229-private/readside-r1/venv/bin/python';PYTHONPATH=H/'df-fr-binance-ws-qualification-20261229-private/venv/lib/python3.12/site-packages';HTTP=PYTHONPATH/'websocket/_http.py'
TRANSPORT=H/'df-fr-shared-transport-r2-20261229-private/transport_r2.py';TPIN='d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3'
AUTH_SCOPE='ONE_CONTROLLED_SAME_ROUTE_MARK_SUCCESSOR_NO_OLD_MUTATION'
def need(v):M.need(v,'MARK_RESIDENT_ADMISSION')
def private(p,cap=131072):
 M.file_id(p);need(0<p.stat().st_size<=cap);r=p.read_bytes();need(0<len(r)<=cap);return r
def parse(raw):
 def pairs(xs):
  d=dict(xs);need(len(d)==len(xs));return d
 return json.loads(raw,object_pairs_hook=pairs)
def unit_meta(name):
 props=('ActiveState','MainPID','SubState','ExecMainStatus','FragmentPath','DropInPaths','NeedDaemonReload','LoadState','ExecStart','Restart','RestartForceExitStatus','RuntimeMaxUSec','NRestarts','InvocationID')
 cmd=['systemctl','--user','show',name]
 for p in props:cmd+=['-p',p]
 z=subprocess.run(cmd,capture_output=True,text=True,timeout=3);need(z.returncode==0)
 return dict(x.split('=',1) for x in z.stdout.splitlines() if '=' in x)
def unit_guard():
 q=unit_meta(UNIT)
 need(q['ActiveState'] in ('active','activating') and q['MainPID']==str(os.getpid()) and q['FragmentPath']==str(UNIT_PATH) and q['DropInPaths']=='' and q['NeedDaemonReload']=='no' and q['LoadState']=='loaded')
 need(q['ExecStart'].startswith(f'{{ path={PY} ; argv[]={PY} -B {DEPLOY}/admission.py ; ignore_errors=no ; ') and q['ExecStart'].count('argv[]=')==1 and q['Restart']=='no' and q['RestartForceExitStatus']=='' and q['RuntimeMaxUSec'] in ('1d 2min','86520s'))
 return M.sha(UNIT_PATH)
OLD=H/'df-fr-um-shared-mark-funding-20270102-future-private-r2'
OLD_UNIT='df-fr-um-shared-mark-funding-20270102-r2.service'
OLD_UNIT_PIN='71c8a696fbeddc6354e2cabd0470a89f8d5a29bee19a78cf21ef4e8ea5add9a8'
OLD_PINS={'admission.py':'ab3b0ce38ee5cfb6dcb2224da4b88046ad536ff6d9c175413dbac163aea4e917','mark_shared.py':'6e7817237d285c9018fbeb798d75677ad62bef8c77bba91b7a6ef8c013837668','resident.py':'fbe5375115a87908c2382b9eb32af783f5d71258211e9d3b59a472761ab9a979','stage_driver.py':'5a226b76cd5f834b0e68f3e092e71438484ad1f0ea6ac5bd0fb8c1cd22fe4059'}
SUCCESSOR=H/'df-fr-um-shared-resident-successor-20270102-future-private-r4'
KPINS={'admission.py':'fdd71ec03abb1fcff88c6f3b9b8ee62bc271767890df89bada7c7e08278f327f','shared_um.py':'a4c428e24489a50d213b4323509555e0a1f01593f534b87b98d586e761c92acb','resident.py':'e7f0fbf1f6424795799c9de0b87d7121103ebfbc57159c35a0e665f0698d0623','stage_driver.py':'3e3eb4e313ff6db002745b45d926dfe2c21147e87641a55874d83aa36bd2644c'}
OLD_NAMES=('mark-authorized.private.json','standalone-review.private.json','mark-identity.private.json','resident-reserved.json','resident-terminal.json')+tuple(f'attempt-{i:03d}-{kind}.json' for i in (1,2,3) for kind in ('reserved','terminal'))
def old_unit():
 q=unit_meta(OLD_UNIT);need(q['ActiveState']=='failed' and q['MainPID']=='0' and q['ExecMainStatus']=='78' and q['FragmentPath']==str(H/'.config/systemd/user'/OLD_UNIT) and q['DropInPaths']=='' and q['NeedDaemonReload']=='no' and q['Restart']=='no' and M.sha(H/'.config/systemd/user'/OLD_UNIT)==OLD_UNIT_PIN)
def stat_db(p):
 need(not any(os.path.lexists(str(p)+x) for x in ('-journal','-wal','-shm')))
 st=p.lstat();need(M.file_id(p)==[st.st_dev,st.st_ino]);return [st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns]
def old_metadata(path,cfg):
 with M.short_read(path) as q:
  M.db_contract(q,M.SCOPE,cfg)
  need(q.execute('SELECT count(*),count(CASE WHEN witness_mono>received_mono THEN 1 END) FROM observations').fetchone()==(915,915))
  need(q.execute('SELECT count(*) FROM sessions').fetchone()==(2,) and q.execute("SELECT count(*) FROM sessions WHERE state='INTERRUPTED'").fetchone()==(2,))
  for k in ('prior_missing_witness','conflict','invalid','out_of_order','capacity'):
   need(q.execute('SELECT n FROM quality WHERE key=?',(k,)).fetchone()==(0,))
 return {'observations':915,'witnesses':915,'interrupted_sessions':2}
def pure_terminal(r):
 need(r['resident-reserved.json']=={'scope':'INDEPENDENTLY_ADMITTED_REFERENCE_ONLY','attempts':24,'seconds':86400})
 need(r['resident-terminal.json']=={'reason':'PERMANENT_OR_UNKNOWN_HOLD','raw_market_values_output':0,'economic_values_output':0})
 for i in (1,2,3):need(r[f'attempt-{i:03d}-reserved.json']=={'attempt':i,'state':'RESERVED_SUBMISSION_UNKNOWN'})
 for i,cat,n,detail in ((1,'ESTABLISHED_EOF_NO_CLOSE_FRAME',12,'ESTABLISHED_EOF_NO_CLOSE_FRAME'),(2,'TRANSPORT_TIMEOUT',903,'DATA_STALE'),(3,'LOCAL_PREPARATION',0,'NONE')):
  z=r[f'attempt-{i:03d}-terminal.json'];need(z['attempt']==i and z['attempt_count']==(1 if i<3 else 0) and z['verified_101']==(i<3) and z['category']==cat and z['receive_detail']==detail and z['durable_contiguous_progress']==n and z['raw_market_values_output']==z['economic_values_output']==0)
def pure_lineage(old,oa,k,ka,l,mark,ma,now,boot):
 cfg=mark['cfg'];prior=ka['observed']['prior']
 need(ka['scope']=='ONE_CONTROLLED_SAME_ROUTE_UM_SUCCESSOR_NO_OLD_MUTATION' and mark['scope']==M.SCOPE and ma['scope']=='ONE_SHARED_NONFROZEN_UM_MARK_ONLY_RESIDENT_LEASE_R2')
 need(l=={'scope':'SAME_PRODUCT_NEW_INDEPENDENT_SOURCE_EPOCH','predecessor_namespace':old['namespace'],'predecessor_db_identity':old['db_identity'],'successor_namespace':k['namespace'],'successor_db_identity':k['db_identity'],'fence_stat':prior['fence_stat'],'original_lease_end_ns':prior['lease_end_ns'],'old_ledger_reused':False,'cross_gap_economics':False})
 need(cfg['kline_namespace']==old['namespace']==prior['namespace'] and cfg['kline_db_identity']==old['db_identity']==prior['db_stat'][:2] and k['db_identity']!=old['db_identity'] and k['namespace']!=old['namespace'])
 sym=k['symbol'];need(k['symbol']==old['symbol']==cfg['symbol'] and k['source']==old['source']=='wss://fstream.binance.com/market/ws/'+sym.lower()+'@kline_1m' and cfg['source']=='wss://fstream.binance.com/market/stream?streams='+sym.lower()+'@markPrice')
 need(prior['market_id']==oa['observed']['market_id']==cfg['contract_id'] and prior['source_sha']==hashlib.sha256(k['source'].encode()).hexdigest())
 need(k['boot']==old['boot']==cfg['boot']==boot==prior['boot'] and k['lease_end_ns']==ka['expires_mono_ns']<=prior['lease_end_ns'] and cfg['lease_end_ns']==old['lease_end_ns']==prior['lease_end_ns'] and ma['expires_mono_ns']<=cfg['lease_end_ns'] and now<min(k['lease_end_ns'],ma['expires_mono_ns']))
 return M.bind_product(k,cfg['contract_id'],cfg['listing'],boot,now)
def source_proof():
 need(R==DEPLOY)
 need(all(M.sha(KLINE/n)==h for n,h in KLINE_PINS.items()) and all(M.sha(SUCCESSOR/n)==h for n,h in KPINS.items()) and all(M.sha(OLD/n)==h for n,h in OLD_PINS.items()))
 old_unit()
 paths=[OLD/n for n in OLD_NAMES]
 kp=[KLINE/'source-identity.private.json',KLINE/'source-authorized.private.json',SUCCESSOR/'source-identity.private.json',SUCCESSOR/'source-authorized.private.json',SUCCESSOR/'source-lineage.private.json']
 records={p:private(p) for p in paths+kp};r={p.name:parse(records[p]) for p in paths}
 pure_terminal(r)
 mark,ma=r['mark-identity.private.json'],r['mark-authorized.private.json'];old,oa,k,ka,l=[parse(records[p]) for p in kp]
 need(mark['mark_namespace']==hashlib.sha256(records[OLD/'mark-authorized.private.json']).hexdigest() and old['namespace']==hashlib.sha256(records[kp[1]]).hexdigest() and k['namespace']==hashlib.sha256(records[kp[3]]).hexdigest())
 need(ma['observed']['kline_identity_sha']==hashlib.sha256(records[kp[0]]).hexdigest() and ma['observed']['kline_auth_sha']==hashlib.sha256(records[kp[1]]).hexdigest())
 need(old['path']==str(KLINE/'live.sqlite') and k['path']==str(SUCCESSOR/'live.sqlite') and M.file_id(Path(old['path']))==old['db_identity'] and M.file_id(Path(k['path']))==k['db_identity'])
 boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip();cfg=pure_lineage(old,oa,k,ka,l,mark,ma,time.monotonic_ns(),boot)
 db=OLD/'lane-000/events.sqlite';ds=stat_db(db);need(ds[:2]==mark['mark_db_identity']);meta=old_metadata(db,mark['cfg']);need(stat_db(db)==ds)
 f=fence_path(cfg['symbol']);st=f.lstat();need(M.file_id(f)==[st.st_dev,st.st_ino] and st.st_size==0)
 need((OLD/'mark-authorized.private.json').lstat().st_mtime_ns<=st.st_mtime_ns<=st.st_ctime_ns<=(OLD/'mark-identity.private.json').lstat().st_mtime_ns)
 prior={'old_namespace':mark['mark_namespace'],'old_db_stat':ds,'old_metadata':meta,'fence_stat':[st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns],'marker_pins':{str(p):hashlib.sha256(v).hexdigest() for p,v in records.items()},'boot':boot,'lease_end_ns':min(ma['expires_mono_ns'],k['lease_end_ns']),'route_sha':hashlib.sha256(cfg['source'].encode()).hexdigest()}
 return cfg,prior,records
def fence_path(sym):
 M.root_private(FENCE_ROOT);need(type(sym)is str and re.fullmatch('[A-Z0-9]{1,30}USDT',sym) is not None and sym not in ('BTCUSDT','ETHUSDT','SOLUSDT'))
 return FENCE_ROOT/(sym+'.mark.lock')
def existing_fence(sym,prior):
 path=fence_path(sym);fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  verify_fence(sym,fd,prior);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);verify_fence(sym,fd,prior);return fd
 except Exception:os.close(fd);raise
def verify_fence(sym,fd,prior):
 path=fence_path(sym);a=os.fstat(fd);b=path.lstat()
 need(M.file_id(path)==[a.st_dev,a.st_ino] and [a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns]==prior['fence_stat']==[b.st_dev,b.st_ino,b.st_size,b.st_mtime_ns,b.st_ctime_ns])
def light_prior(cfg,prior,records,fd):
 old_unit();need(stat_db(OLD/'lane-000/events.sqlite')==prior['old_db_stat'])
 need(all(private(p)==v for p,v in records.items()))
 need(all(M.sha(KLINE/n)==h for n,h in KLINE_PINS.items()) and all(M.sha(SUCCESSOR/n)==h for n,h in KPINS.items()) and all(M.sha(OLD/n)==h for n,h in OLD_PINS.items()))
 need(Path('/proc/sys/kernel/random/boot_id').read_text().strip()==prior['boot'] and M.file_id(SUCCESSOR/'live.sqlite')==cfg['kline_db_identity'])
 verify_fence(cfg['symbol'],fd,prior)
def census(c,prior,now):
 need(set(c)=={'scope','boot','route_sha','reviewed_ns','known_same_mark_route_writers_absent','known_predecessor_fence_stat','limit'})
 need(c['scope']=='INDEPENDENT_CURRENT_MARK_SUCCESSOR_WRITER_CENSUS' and c['boot']==prior['boot'] and c['route_sha']==prior['route_sha'] and c['known_predecessor_fence_stat']==prior['fence_stat'] and type(c['reviewed_ns'])is int and 0<=now-c['reviewed_ns']<=300*10**9 and c['known_same_mark_route_writers_absent'] is True and c['limit']=='KNOWN_COOPERATIVE_WRITERS_ONLY')
def authorize(a,ob,now):
 need(set(a)=={'scope','observed','created_mono_ns','expires_mono_ns','max_attempts','max_streak'})
 need(a['scope']==AUTH_SCOPE and a['observed']==ob and type(a['created_mono_ns'])is int and type(a['expires_mono_ns'])is int and 0<=now-a['created_mono_ns']<=300*10**9 and now<a['expires_mono_ns']<=ob['prior']['lease_end_ns'] and type(a['max_attempts'])is int and a['max_attempts']==21 and type(a['max_streak'])is int and a['max_streak']==6)
def actual():
 if R!=DEPLOY:return 78
 os.umask(0o077);fd=None;stage='LOCAL_SETUP'
 try:
  M.root_private(R);need(os.getuid()==1000 and Path(sys.executable)==PY and os.environ.get('PYTHONPATH')==str(PYTHONPATH) and not urllib.request.getproxies())
  fs=subprocess.run(['findmnt','-n','-o','FSTYPE','-T',str(R)],capture_output=True,text=True,timeout=3);need(fs.returncode==0 and fs.stdout.strip()=='ext4' and M.sha(HTTP)==C.HTTP_PIN)
  stage='SOURCE_PROOF';cfg,prior,records=source_proof();unitsha=unit_guard()
  authp=R/'mark-authorized.private.json';reviewp=R/'standalone-review.private.json';auth=private(authp);rev=private(reviewp);a=parse(auth);census(parse(rev),prior,time.monotonic_ns())
  pins={n:M.sha(R/n) for n in ('admission.py','mark_shared.py','resident.py','stage_driver.py')}
  ob={'namespace':str(R),'unit':UNIT,'unit_sha':unitsha,'prior':prior,'local_pins':pins,'review_sha':hashlib.sha256(rev).hexdigest(),'base_pin':M.BASE_PIN,'window_pin':M.WINDOW_PIN,'phase_pins':{'http':C.HTTP_PIN,'handshake':C.HANDSHAKE_PIN,'socket':C.SOCKET_PIN,'core':C.CORE_PIN,'ssl':C.SSL_PIN}}
  stage='AUTH_CENSUS';authorize(a,ob,time.monotonic_ns())
  need(not any(os.path.lexists(R/n) for n in ('lane-000','mark-identity.private.json','resident-reserved.json','resident-terminal.json','resident.lock','mark-lineage.private.json','successor-reserved.private.json')))
  stage='FENCE';fd=existing_fence(cfg['symbol'],prior);light_prior(cfg,prior,records,fd);S.marker(R,'successor-reserved.private.json',{'scope':AUTH_SCOPE,'predecessor_namespace':prior['old_namespace'],'authorization_sha':hashlib.sha256(auth).hexdigest(),'fence_stat':prior['fence_stat']})
  # Only after final active source proof and exact private Mark fence:
  stage='DB_INIT';lane=R/'lane-000';lane.mkdir(mode=0o700);m,strict=M.pinned_mark(R,lane,cfg)
  with m.connect(lane,M.SCOPE,create=True):pass
  db=lane/'events.sqlite';ident={'cfg':cfg,'scope':M.SCOPE,'mark_namespace':hashlib.sha256(auth).hexdigest(),'mark_db_identity':M.file_id(db)}
  need(ident['mark_db_identity']!=prior['old_db_stat'][:2]);S.marker(R,'mark-identity.private.json',ident);lineage={'scope':'SAME_PRODUCT_NEW_INDEPENDENT_MARK_EPOCH','predecessor_namespace':prior['old_namespace'],'predecessor_db_identity':prior['old_db_stat'][:2],'successor_namespace':ident['mark_namespace'],'successor_db_identity':ident['mark_db_identity'],'original_lease_end_ns':prior['lease_end_ns'],'old_ledger_reused':False,'cross_gap_economics':False};S.marker(R,'mark-lineage.private.json',lineage)
  t=M.load(TRANSPORT,TPIN,'mark_shared_transport');need(C.phase_pins(t));CS=M.F.load(M.F.SCALE,'mark_control_limit')
  class Limited(t.ObservedWebSocket):
   def __init__(self,*args,**kw):super().__init__(*args,**kw);self.budget=CS.ControlWindow(('UM','MARKET'))
   def send_frame(self,frame):
    from websocket import ABNF
    kind='PONG' if frame.opcode==ABNF.OPCODE_PONG else 'PING' if frame.opcode==ABNF.OPCODE_PING else 'CONTROL'
    need(self.budget.allow(time.monotonic_ns(),kind));return super().send_frame(frame)
  t.ObservedWebSocket=Limited;t.websocket.enableTrace(False)
  def live_admission():
   light_prior(cfg,prior,records,fd);need(private(authp)==auth and private(reviewp)==rev and parse(private(R/'mark-identity.private.json'))==ident)
   need(parse(private(R/'mark-lineage.private.json'))==lineage and C.phase_pins(t))
   need(unit_guard()==unitsha and M.file_id(db)==ident['mark_db_identity'] and time.monotonic_ns()<a['expires_mono_ns'] and not urllib.request.getproxies() and M.sha(HTTP)==C.HTTP_PIN)
   need(all(M.sha(R/n)==v for n,v in pins.items()))
  def connector():return t.connect(cfg['source'],timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
  stage='RUN';result=S.run(root=R,G=M.driver(),T=t,connector=connector,writer_factory=lambda cn,cw:M.MarkWriter(m,lane,M.SCOPE,cn,cw,cfg),guard=lambda:M.guard_closed(db,M.SCOPE,cfg),pre_connect=lambda:None,clock=time,scope='INDEPENDENTLY_ADMITTED_REFERENCE_ONLY',max_attempts=21,max_seconds=86400,max_streak=6,live_admission=live_admission,lease_expiry_ns=a['expires_mono_ns'])
  light_prior(cfg,prior,records,fd);return 0 if result=='LEASE_EXHAUSTED' else 78
 except Exception:print('MARK_RESIDENT_HOLD_'+stage,file=sys.stderr);return 78
 finally:
  if fd is not None:os.close(fd)
if __name__=='__main__':raise SystemExit(actual())
