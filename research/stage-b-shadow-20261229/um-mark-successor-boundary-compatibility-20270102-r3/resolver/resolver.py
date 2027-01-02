"""Local same-product Mark compatibility resolver for one controlled
Kline successor. Source-only; no connector and no market payload read here.
Never transfers old economic state, ledger, targets or pending intervals."""
from pathlib import Path
import os,sys,time,json,hashlib,stat,sqlite3,contextlib,subprocess,importlib.util,re
H=Path.home();R=Path(__file__).resolve().parent
DEPLOY=H/'df-fr-um-mark-successor-compatibility-20270102-future-private-r3'
OLD=H/'df-fr-um-shared-resident-20270102-future-private-r3'
KLINE=H/'df-fr-um-shared-resident-successor-20270102-future-private-r4'
OLD_MARK=H/'df-fr-um-shared-mark-funding-20270102-future-private-r2'
MARK=H/'df-fr-um-shared-mark-funding-successor-20270102-future-private-r3'
KUNIT='df-fr-um-shared-resident-successor-20270102-r4.service'
MUNIT='df-fr-um-shared-mark-funding-successor-20270102-r3.service'
KPINS={'admission.py':'fdd71ec03abb1fcff88c6f3b9b8ee62bc271767890df89bada7c7e08278f327f','resident.py':'e7f0fbf1f6424795799c9de0b87d7121103ebfbc57159c35a0e665f0698d0623','shared_um.py':'a4c428e24489a50d213b4323509555e0a1f01593f534b87b98d586e761c92acb','stage_driver.py':'3e3eb4e313ff6db002745b45d926dfe2c21147e87641a55874d83aa36bd2644c'}
OMPINS={'admission.py':'ab3b0ce38ee5cfb6dcb2224da4b88046ad536ff6d9c175413dbac163aea4e917','mark_shared.py':'6e7817237d285c9018fbeb798d75677ad62bef8c77bba91b7a6ef8c013837668','resident.py':'fbe5375115a87908c2382b9eb32af783f5d71258211e9d3b59a472761ab9a979','stage_driver.py':'5a226b76cd5f834b0e68f3e092e71438484ad1f0ea6ac5bd0fb8c1cd22fe4059'}
MPINS={'admission.py':'28d27228f4c3b7f1acc1fa184c300c429fb8e8be64e102f35a7f0cba462d83a0','mark_shared.py':'7606ecec5bb92f21d0e751b880d1ffd3ca2dac28901b4e5d930adac14db5c2c3','resident.py':'b43147b819a29d0e93df375f8777b32377fc6bb7b0ac894444483e56e0cba878','stage_driver.py':'3e3eb4e313ff6db002745b45d926dfe2c21147e87641a55874d83aa36bd2644c'}
UPINS={KUNIT:'8a22f6734998804be57beb9d506e710bd38ed7372ab6347ca5933f22b09e37fe',MUNIT:'60b848ee408d2cff3de1e25a792e7d4496839f3c8ea8c894590410180d03a102'}
PY=H/'df-fr-wide-shadow-synthetic-20261229-private/readside-r1/venv/bin/python'
NS=10**9
def need(v,r='MARK_SUCCESSOR_HOLD'):
 if not v:raise ValueError(r)
def file_id(p):
 st=p.lstat();need(p.resolve()==p and stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid(),'PRIVATE_FILE');return [st.st_dev,st.st_ino]
def sha(p):
 need(p.resolve()==p and p.is_file(),'PIN_FILE');return hashlib.sha256(p.read_bytes()).hexdigest()
def private(p):
 file_id(p);need(0<p.stat().st_size<=131072,'PRIVATE_SIZE');r=p.read_bytes()
 def pairs(xs):
  d=dict(xs);need(len(d)==len(xs),'JSON_DUPLICATE');return d
 return json.loads(r,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('JSON_CONSTANT'))),hashlib.sha256(r).hexdigest()
def pure(k,ka,l,old,mark,ma,fact,pair,ks,now,boot):
 """Only typed local evidence, no source authority invented. Caller must
 independently bind exact files/active unit IDs before invoking."""
 cfg=mark['cfg'];prior=ka['observed']['prior']
 need(ka['scope']=='ONE_CONTROLLED_SAME_ROUTE_UM_SUCCESSOR_NO_OLD_MUTATION' and mark['scope']=='UM_SHARED_MARK_SOURCE_REFERENCE_ONLY' and ma['scope']=='ONE_SHARED_NONFROZEN_UM_MARK_ONLY_RESIDENT_LEASE_R2','COMPAT_SCOPE')
 need(l=={'scope':'SAME_PRODUCT_NEW_INDEPENDENT_SOURCE_EPOCH','predecessor_namespace':old['namespace'],'predecessor_db_identity':old['db_identity'],'successor_namespace':k['namespace'],'successor_db_identity':k['db_identity'],'fence_stat':prior['fence_stat'],'original_lease_end_ns':prior['lease_end_ns'],'old_ledger_reused':False,'cross_gap_economics':False},'LINEAGE')
 need(cfg['kline_namespace']==old['namespace']==prior['namespace'] and cfg['kline_db_identity']==old['db_identity']==prior['db_stat'][:2] and k['db_identity']!=old['db_identity'] and k['namespace']!=old['namespace'],'DISTINCT_KLINE')
 sym=k['symbol'];need(type(sym)is str and sym not in ('BTCUSDT','ETHUSDT','SOLUSDT') and re.fullmatch('[A-Z0-9]{1,30}USDT',sym),'PRODUCT')
 need(k['symbol']==old['symbol']==cfg['symbol']==fact['symbol'] and k['source']==old['source']=='wss://fstream.binance.com/market/ws/'+sym.lower()+'@kline_1m' and cfg['source']=='wss://fstream.binance.com/market/stream?streams='+sym.lower()+'@markPrice','SAME_PRODUCT_ROUTE')
 need(prior['market_id']==cfg['contract_id']==fact['contract_id'] and prior['source_sha']==hashlib.sha256(k['source'].encode()).hexdigest(),'MARKET_BIND')
 need(k['boot']==old['boot']==cfg['boot']==fact['boot']==boot==prior['boot'] and k['lease_end_ns']==ka['expires_mono_ns']<=prior['lease_end_ns'] and cfg['lease_end_ns']==old['lease_end_ns']==prior['lease_end_ns'] and ma['expires_mono_ns']<=cfg['lease_end_ns'] and now<min(k['lease_end_ns'],cfg['lease_end_ns'],ma['expires_mono_ns']),'LEASE_BOOT')
 need(set(fact)=={'scope','kline_namespace','symbol','contract_id','boot','clock','generation','segment','event_ms','next_funding_ms','received_mono_ns','witness_mono_ns','absolute_clock','funding_rate_status'} and all(type(fact[k]) is int and fact[k]>0 for k in ('generation','segment','event_ms','next_funding_ms','received_mono_ns','witness_mono_ns')),'FACT_SCHEMA')
 need(fact['scope']=='UM_MARK_SCHEDULE_LOCAL_INDICATIVE_ONLY' and fact['kline_namespace']==old['namespace'] and fact['event_ms']<fact['next_funding_ms'] and fact['absolute_clock']=='UNKNOWN' and fact['funding_rate_status']=='UNKNOWN_NOT_FINAL','SCHEDULE_SCOPE')
 need(ks['generation']>0 and ks['segment']>0 and ks['count']>=1 and ks['connected_mono_ns']<ks['segment_first_received_ns']<ks['segment_first_witness_ns']<=ks['last_witness_ns']<=now and ks['last_received_ns']<ks['last_witness_ns'],'KLINE_WITNESS')
 need(type(pair)is list and len(pair)==2 and all(type(x)is tuple and len(x)==8 and all(type(z)is int for z in x) for x in pair),'MARK_PAIR')
 a,b=pair
 need(b[0]==a[0]+1 and a[2:4]==b[2:4]==(fact['generation'],fact['segment']) and b[1]==fact['event_ms'] and 0<b[1]-a[1]<=3000 and a[6]==b[6]==fact['next_funding_ms'] and a[7]==b[7]==1,'MARK_PAIR_CONTINUITY')
 need(ks['segment_first_witness_ns']<a[4]<a[5]<b[4]==fact['received_mono_ns']<b[5]==fact['witness_mono_ns']<=now and now-fact['witness_mono_ns']<=9*NS,'POST_SUCCESSOR_FRESH_MARK')
 adapted=dict(fact,kline_namespace=k['namespace'])
 proof={'scope':'SAME_PRODUCT_MARK_SUCCESSOR_COMPATIBILITY_ONLY','mark_namespace':mark['mark_namespace'],'predecessor_namespace':old['namespace'],'successor_namespace':k['namespace'],'successor_db_identity':k['db_identity'],'successor_generation':ks['generation'],'successor_segment':ks['segment'],'successor_connected_ns':ks['connected_mono_ns'],'successor_segment_first_witness_ns':ks['segment_first_witness_ns'],'mark_generation':fact['generation'],'mark_segment':fact['segment'],'mark_first_receive_ns':a[4],'mark_first_witness_ns':a[5],'mark_witness_ns':fact['witness_mono_ns'],'checked_ns':now,'old_ledger_reused':False,'cross_gap_economics':False,'formal_qualification':'NOT_EVALUATED'}
 return adapted,proof
def mark_successor_pure(k,old,om,oma,m,ma,ml,fact,now):
 """Assert explicit R3 Mark lineage. Do not reuse old observations/funding."""
 oc=om['cfg'];c=m['cfg'];pr=ma['observed']['prior']
 need(ma['scope']=='ONE_CONTROLLED_SAME_ROUTE_MARK_SUCCESSOR_NO_OLD_MUTATION' and m['scope']==om['scope']=='UM_SHARED_MARK_SOURCE_REFERENCE_ONLY','MARK_SUCCESSOR_SCOPE')
 need(c==dict(oc,kline_namespace=k['namespace'],kline_db_identity=k['db_identity'],lease_end_ns=k['lease_end_ns']),'MARK_NEW_CONFIG')
 need(ml=={'scope':'SAME_PRODUCT_NEW_INDEPENDENT_MARK_EPOCH','predecessor_namespace':om['mark_namespace'],'predecessor_db_identity':om['mark_db_identity'],'successor_namespace':m['mark_namespace'],'successor_db_identity':m['mark_db_identity'],'original_lease_end_ns':pr['lease_end_ns'],'old_ledger_reused':False,'cross_gap_economics':False},'MARK_LINEAGE')
 need(pr['old_namespace']==om['mark_namespace'] and pr['old_db_stat'][:2]==om['mark_db_identity'] and m['mark_namespace']!=om['mark_namespace'] and m['mark_db_identity']!=om['mark_db_identity'],'MARK_DISTINCT')
 need(pr['route_sha']==hashlib.sha256(c['source'].encode()).hexdigest() and pr['boot']==c['boot'] and pr['lease_end_ns']==min(oma['expires_mono_ns'],k['lease_end_ns']) and now<ma['expires_mono_ns']<=pr['lease_end_ns'],'MARK_LEASE')
 need(fact['kline_namespace']==k['namespace'] and fact['symbol']==c['symbol'] and fact['contract_id']==c['contract_id'],'MARK_NEW_FACT')
 # Old pure predicate only proves original source lineage and timing. The new
 # fact remains from R3; adapted copy for legacy guard does not transfer rows.
 return dict(fact,kline_namespace=old['namespace'])
@contextlib.contextmanager
def short_read(path):
 file_id(path);q=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,isolation_level=None,timeout=.1);deadline=time.monotonic()+1
 try:q.execute('PRAGMA query_only=ON');q.set_progress_handler(lambda:int(time.monotonic()>=deadline),1000);q.execute('BEGIN');yield q
 finally:
  try:q.rollback()
  finally:q.close()
 need(time.monotonic()<deadline,'READ_BUDGET')
def kline_active(d,now):
 path=Path(d['path']);need(path==KLINE/'live.sqlite' and file_id(path)==d['db_identity'],'KLINE_DB')
 with short_read(path) as q:
  need(q.execute('PRAGMA application_id').fetchone()==(0x4446524a,) and q.execute('PRAGMA user_version').fetchone()==(1,),'KLINE_SCHEMA')
  need(q.execute('SELECT scope,source,capacity FROM meta WHERE singleton=1').fetchone()==(d['scope'],d['source'],d['capacity']),'KLINE_SOURCE')
  need(q.execute("SELECT count(*) FROM sessions WHERE state='HOLD'").fetchone()==(0,),'KLINE_HOLD')
  g=q.execute("SELECT generation,connected_mono FROM sessions WHERE state='ACTIVE'").fetchall()
  s=q.execute("SELECT generation,segment,last_index FROM segments WHERE state='ACTIVE'").fetchall()
  need(len(g)==len(s)==1 and g[0][0]==s[0][0] and s[0][2]>=1,'KLINE_ACTIVE_WARMUP')
  gen,seg,n=s[0];cn=g[0][1]
  need(q.execute('SELECT count(*),min(record_index),max(record_index) FROM observations WHERE generation=? AND segment=?',(gen,seg)).fetchone()==(n,1,n),'KLINE_CONTIGUITY')
  m=q.execute('SELECT received_mono,witness_mono FROM observations WHERE generation=? AND segment=? AND record_index=?',(gen,seg,n)).fetchone()
  first=q.execute('SELECT received_mono,witness_mono FROM observations WHERE generation=? AND segment=? AND record_index=1',(gen,seg)).fetchone()
 need(m is not None and first is not None and type(first[1])is int and cn<first[0]<first[1]<=m[1] and type(m[1])is int and cn<m[0]<m[1]<=now,'KLINE_WITNESS')
 return {'generation':gen,'segment':seg,'count':n,'connected_mono_ns':cn,'last_received_ns':m[0],'last_witness_ns':m[1],'segment_first_received_ns':first[0],'segment_first_witness_ns':first[1]}
def mark_pair(path,fact):
 # Exact two latest same active segment schedule rows, metadata only.
 with short_read(path) as q:
  need(q.execute('PRAGMA application_id').fetchone()==(0x44464D4B,) and q.execute('PRAGMA user_version').fetchone()==(1,),'MARK_SCHEMA')
  need(q.execute("SELECT g FROM sessions WHERE state='ACTIVE'").fetchall()==[(fact['generation'],)],'MARK_ACTIVE')
  rows=q.execute('SELECT seq,event_ms,g,segment,received_mono,witness_mono,next_funding_ms,schedule_pre_event FROM observations WHERE g=? ORDER BY seq DESC LIMIT 2',(fact['generation'],)).fetchall()
 need(len(rows)==2 and rows[0][1]==fact['event_ms'] and rows[0][3]==fact['segment'] and rows[0][5]==fact['witness_mono_ns'],'MARK_FACT_MOVED_REFRESH')
 return list(reversed(rows))
def epoch(unit,root):
 path=H/'.config/systemd/user'/unit;need(sha(path)==UPINS[unit],'UNIT_PIN')
 props=('ActiveState','SubState','MainPID','InvocationID','ExecStart','FragmentPath','DropInPaths','NeedDaemonReload','LoadState','Restart','NRestarts','ExecMainStartTimestampMonotonic')
 args=['systemctl','--user','show',unit]
 for n in props:args+=['-p',n]
 z=subprocess.run(args,capture_output=True,text=True,timeout=3);need(z.returncode==0)
 q=dict(x.split('=',1) for x in z.stdout.splitlines() if '=' in x)
 need(q['ActiveState']=='active' and q['SubState']=='running' and int(q['MainPID'])>0 and q['FragmentPath']==str(path) and q['DropInPaths']=='' and q['NeedDaemonReload']=='no' and q['LoadState']=='loaded' and q['Restart']=='no' and q['NRestarts']=='0' and re.fullmatch('[0-9a-f]{32}',q['InvocationID']) and q['InvocationID']!='0'*32,'UNIT_ACTIVE')
 need(q['ExecStart'].startswith(f'{{ path={PY} ; argv[]={PY} -B {root}/admission.py ; ignore_errors=no ; ') and q['ExecStart'].count('argv[]=')==1,'UNIT_EXEC')
 return {'pid':int(q['MainPID']),'invocation':q['InvocationID'],'start_mono_ns':int(q['ExecMainStartTimestampMonotonic'])*1000}
def resolve():
 # Only local deployed program. No source changes or requests.
 need(R==DEPLOY,'SOURCE_ONLY_REFUSAL')
 need(all(sha(KLINE/n)==v for n,v in KPINS.items()) and all(sha(MARK/n)==v for n,v in MPINS.items()) and all(sha(OLD_MARK/n)==v for n,v in OMPINS.items()),'SOURCE_CODE')
 boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip();ke=epoch(KUNIT,KLINE);me=epoch(MUNIT,MARK)
 paths=[KLINE/'source-identity.private.json',KLINE/'source-authorized.private.json',KLINE/'source-lineage.private.json',OLD/'source-identity.private.json',OLD/'source-authorized.private.json',OLD_MARK/'mark-identity.private.json',OLD_MARK/'mark-authorized.private.json',MARK/'mark-identity.private.json',MARK/'mark-authorized.private.json',MARK/'mark-lineage.private.json']
 records=[private(p) for p in paths]
 (k,kh),(ka,kah),(l,lh),(old,oh),(oa,oah),(om,omh),(oma,omah),(mark,mh),(ma,mah),(ml,mlh)=records
 need(k['namespace']==kah and old['namespace']==oah and om['mark_namespace']==omah and mark['mark_namespace']==mah and oma['observed']['kline_identity_sha']==oh and oma['observed']['kline_auth_sha']==oah,'SOURCE_AUTHORITY')
 pr=ma['observed']['prior'];need(pr['marker_pins'][str(paths[5])]==omh and pr['marker_pins'][str(paths[6])]==omah and pr['marker_pins'][str(paths[0])]==kh and pr['marker_pins'][str(paths[1])]==kah and pr['marker_pins'][str(paths[2])]==lh,'MARK_AUTH_LINEAGE')
 need(k['path']==str(KLINE/'live.sqlite') and old['path']==str(OLD/'live.sqlite') and file_id(MARK/'lane-000/events.sqlite')==mark['mark_db_identity'] and file_id(OLD_MARK/'lane-000/events.sqlite')==om['mark_db_identity'],'MARK_DB')
 def old_sealed():
  db=OLD_MARK/'lane-000/events.sqlite';st=db.lstat()
  need(file_id(db)==pr['old_db_stat'][:2] and [st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns]==pr['old_db_stat'],'OLD_MARK_SEALED')
  need(not any(os.path.lexists(str(db)+x) for x in ('-journal','-wal','-shm')),'OLD_MARK_SEALED')
  expected_paths={str(p) for p in paths[:7]}|{str(OLD_MARK/n) for n in ('standalone-review.private.json','resident-reserved.json','resident-terminal.json')}|{str(OLD_MARK/f'attempt-{i:03d}-{kind}.json') for i in (1,2,3) for kind in ('reserved','terminal')}
  need(set(pr['marker_pins'])==expected_paths,'OLD_MARK_PIN_SET')
  for path,digest in pr['marker_pins'].items():
   need(Path(path).is_absolute() and private(Path(path))[1]==digest,'OLD_MARK_CUSTODY')
 old_sealed()
 need(not any(os.path.lexists(x) for x in (KLINE/'resident-terminal.json',MARK/'resident-terminal.json')),'SOURCE_TERMINAL')
 now=time.monotonic_ns();ks=kline_active(k,now);need(ke['start_mono_ns']<=ks['connected_mono_ns'],'KLINE_START')
 p=MARK/'mark_shared.py';spec=importlib.util.spec_from_file_location('exact_mark_successor_source_r3',p);mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod
 sys.path.insert(0,str(MARK))
 try:spec.loader.exec_module(mod)
 finally:sys.path.pop(0)
 fact=mod.schedule_fact(MARK/'lane-000/events.sqlite',mark['scope'],mark['cfg'],time.monotonic_ns());pair=mark_pair(MARK/'lane-000/events.sqlite',fact)
 end=time.monotonic_ns();ks2=kline_active(k,end)
 need((ks['generation'],ks['segment'],ks['connected_mono_ns'])==(ks2['generation'],ks2['segment'],ks2['connected_mono_ns']) and epoch(KUNIT,KLINE)==ke and epoch(MUNIT,MARK)==me and [private(p) for p in paths]==records,'SOURCE_CHANGED')
 old_sealed()
 prior_fact=mark_successor_pure(k,old,om,oma,mark,ma,ml,fact,end)
 adapted,proof=pure(k,ka,l,old,om,oma,prior_fact,pair,ks2,end,boot)
 need(adapted==fact,'MARK_FACT_REBIND')
 proof.update(mark_namespace=mark['mark_namespace'],mark_predecessor_namespace=om['mark_namespace'],kline_epoch=ke,mark_epoch=me,mark_identity_sha=mh,kline_identity_sha=kh,lineage_sha=lh,mark_lineage_sha=mlh,mark_predecessor_identity_sha=omh)
 return adapted,proof
if __name__=='__main__':raise SystemExit(78)
