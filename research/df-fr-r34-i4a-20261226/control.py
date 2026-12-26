"""Local test-only evidence audit task; no HTTP service, real account, financial action, or arbitrary command."""
import pathlib,sqlite3,sys,json,hashlib,html
import p0_helpers as h
P=pathlib.Path(__file__).parent
f=h.policy((P/'freeze.json').read_bytes())
assert h.sha((P/'freeze.json').read_bytes())=='de22528b19b1885a8bbfb71fa0fa95f309c0b4ec7ecfa4c8aa2656c0d7b5088f'
def pinned(n):
 b=(P/n).read_bytes();assert h.sha(b)==f['sources'][n];return b
U=json.loads(pinned('u4.json'));I2=json.loads(pinned('i2.json'));I3=json.loads(pinned('i3.json'));X=json.loads(pinned('x05c.json'))
trace=json.loads(pinned('positive.json'))['rows']['rows'];assert len(trace)==120
JOB=f['job'];source_sha=f['sources']['positive.json']
def init(db):
 db.executescript("CREATE TABLE job(j TEXT PRIMARY KEY, source TEXT NOT NULL,state TEXT NOT NULL,cursor INTEGER,rev INTEGER); CREATE TABLE effects(i INTEGER PRIMARY KEY,event_sha TEXT NOT NULL); CREATE TABLE commands(cmd TEXT PRIMARY KEY,request_sha TEXT NOT NULL,result BLOB NOT NULL);")
 db.execute('INSERT INTO job VALUES(?,?,?,?,?)',(JOB,source_sha,'RUNNING',0,0));db.commit()
def snapshot(db):
 j,source,state,cursor,rev=db.execute('SELECT * FROM job').fetchone()
 assert j==JOB and source==source_sha and cursor==db.execute('SELECT COUNT(*) FROM effects').fetchone()[0]
 return {'job':j,'source_sha256':source,'state':state,'cursor':cursor,'revision':rev,'total':len(trace),'scope':'SYNTHETIC_EVIDENCE_AUDIT_ONLY'}
def command(db,cid,op,expected):
 assert isinstance(cid,str) and 0<len(cid)<80 and type(expected) is int
 request=h.sha(h.canonical({'op':op,'expected':expected,'job':JOB,'source':source_sha}))
 with db:
  db.execute('BEGIN IMMEDIATE')
  previous=db.execute('SELECT request_sha,result FROM commands WHERE cmd=?',(cid,)).fetchone()
  if previous:
   if previous[0]!=request:return {'decision':'CONFLICT','current':snapshot(db)}
   return {'decision':'RETRY_NO_EFFECT','original':json.loads(previous[1]),'current':snapshot(db)}
  x=snapshot(db);state=x['state'];cur=x['cursor'];rev=x['revision']
  decision='REJECT_TRANSITION'
  if expected!=rev:decision='STALE'
  elif op=='tick' and state=='RUNNING':
   row=trace[cur];assert type(row['t']) is int and row['t']==trace[0]['t']+cur*60000
   assert row['signal'] in ('WARMUP','LONG','FLAT') and row['action'] in ('NONE','BUY','SELL')
   db.execute('INSERT INTO effects VALUES(?,?)',(cur,h.sha(h.canonical(row))))
   cur+=1;state='COMPLETE' if cur==len(trace) else 'RUNNING';decision='PROCESSED'
  elif op=='pause' and state=='RUNNING':state='PAUSED';decision='PAUSED'
  elif op=='resume' and state=='PAUSED':state='RUNNING';decision='RESUMED'
  elif op=='stop' and state in ('RUNNING','PAUSED'):state='STOPPED';decision='STOPPED'
  if decision in ('PROCESSED','PAUSED','RESUMED','STOPPED'):
   db.execute('UPDATE job SET state=?,cursor=?,rev=? WHERE j=?',(state,cur,rev+1,JOB))
  result={'decision':decision,'current':snapshot(db)}
  db.execute('INSERT INTO commands VALUES(?,?,?)',(cid,request,h.canonical(result)))
  return result
def project(db):
 s=snapshot(db);arms=I2['arms']
 assert I2['status']=='PASS_SCOPED' and I2['real_orders']==0 and I2['formal_activation'] is False and I3['active_esa']==0
 assert U['stage_a']=='HOLD' and U['g2']=='HOLD' and X['status']=='PASS_SCOPED'
 return {'global':{'stage_A':'HOLD','stage_B':'NOT_RUN','stage_C':'NOT_AUTHORIZED','g2':'HOLD','active_esa':I3['active_esa'],'historical_scope':U['scope']},
 'arena':{'prior_fixed_precision':U['precision_case'],'new_fixture_arms':[{'arm':x['arm'],'metrics':x['metrics'],'status':x['status'],'receipt_sha256':x['sha256']} for x in arms],'champion':'NOT_ESTABLISHED','scope':'synthetic fixtures; no cross-fixture aggregation'},
 'virtual_market':{'scope':'I2 synthetic not real activity','virtual_submissions':sum(x['metrics']['submitted_orders'] for x in arms),'positive_fills':sum(x['metrics']['fill_count'] for x in arms),'zero_fill_cancels':sum(x['metrics']['zero_fill_cancels'] for x in arms),'real_orders':I2['real_orders']},
 'research':{'I3':{k:[x['task'] for x in v['route']] for k,v in I3['arms'].items()},'fresh_information':0,'job':s},
 'data_resources':{'prior':U['data'],'replay_rows':X['actual_rows'],'replay_groups':X['actual_groups'],'observed_peak_rss_reduction_fraction':X['peak_rss_reduction_fraction'],'observed_wall_time_ratio':X['wall_time_ratio_stream_over_baseline'],'known_incremental_fee':'UNKNOWN','qualifying_real_coverage':'HOLD'},
 'attention':{'data_qualification':'HOLD','streaming_tradeoff':'LOWER_PEAK_SLOWER_OBSERVED','current_active_production_strategies':'NOT_ESTABLISHED','phone':'NOT_RUN','real_trade':'NOT_AUTHORIZED'},
 'operations':{'local_job_state':s,'allowed_scope':'one pinned local synthetic evidence audit, CLI only; owner browser and access controls NOT_RUN'},
 'sources':f['sources']}
def render(p):
 sections=[]
 for name,body in p.items():
  if name=='sources':continue
  sections.append('<section id="'+html.escape(name)+'"><h2>'+html.escape(name)+'</h2><pre>'+html.escape(json.dumps(body,ensure_ascii=False,indent=2,sort_keys=True))+'</pre></section>')
 return '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DF-FR 协议验证</title><style>body{font:16px system-ui;max-width:980px;margin:auto;padding:1rem}section{border:1px solid #aaa;padding:1rem;margin:1rem 0}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style><h1>固定证据与本地合成后台状态</h1><p>非实时运行控制台，仅本地投影；数据/阶段资格未改变。</p>'+''.join(sections)
if __name__=='__main__':
 op=sys.argv[1];path=pathlib.Path(sys.argv[2])
 db=h.connection(path)
 try:
  if op=='init':init(db);r=snapshot(db)
  elif op=='project':
   r=project(db)
   with open(sys.argv[3],'x') as out:out.write(render(r))
  elif op=='command':r=command(db,sys.argv[3],sys.argv[4],int(sys.argv[5]))
  elif op=='status':r=snapshot(db)
  else:raise ValueError('UNSUPPORTED')
  print(json.dumps(r,sort_keys=True,ensure_ascii=False))
 finally:db.close()
