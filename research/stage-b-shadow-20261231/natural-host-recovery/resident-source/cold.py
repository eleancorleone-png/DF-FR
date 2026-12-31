import pathlib,json,sqlite3,fcntl,os,collections,hashlib,datetime
R=pathlib.Path('/home/northstarlab/df-fr-resident-spot-convergence-r3r1-20261230-private')
checks=0
def need(v,code):
 global checks
 if not v:raise RuntimeError(code)
 checks+=1
def load(p):return json.loads(p.read_text())
outcomes=collections.Counter(); total=0; ids={};times=None;boot=None;last=None
need([q.name for q in sorted(R.glob('attempt-*'))]==[f'attempt-{n:03}' for n in range(1,24)],'attempt ledger')
for n in range(1,24):
 a=R/f'attempt-{n:03}';t=load(a/'terminal.json');r=load(a/'reserved.json');e=a/'epochs/epoch-001';te=load(e/'technical.json');et=load(e/'terminal.private.json');auth=load(a/'start-authorized.json')
 if boot is None:boot=t['boot']
 need(t['boot']==r['boot']==boot and t['attempt']==r['attempt']==auth['attempt']==n,'identity')
 need(auth['authority_private_sha256']==hashlib.sha256((R/'authorized.json').read_bytes()).hexdigest(),'auth')
 need(r['one_connection'] and r['scope']=='ONE_FRESH_EPOCH_NO_SPLICE','reservation')
 need(t['gap_before_this_epoch'] and t['real_orders']==0 and t['no_market_values_output'] and t['no_economic_values_output'],'safety')
 need(times is None or (t['ended_mono']>times[0] and t['ended_wall']>=times[1]),'clock');times=t['ended_mono'],t['ended_wall']
 need(load(e/'attempt.json')=={'epoch':1,'attempts_reserved':1,'no_retry_in_process':True},'epoch')
 need(te['handshake_101']==1 and te['attempts']==1 and te['selected']==30 and te['real_orders']==te['market_values_output']==te['data_hashes_output']==0,'technical')
 ds=sorted(a.glob('lanes/lane-*/live.sqlite'));need(len(ds)==30,'lane count')
 count=0;positive=0;locks=0
 expected='INTERRUPTED' if n==23 else 'CLOSED'
 for q in ds:
  d=sqlite3.connect(q.as_uri()+'?mode=ro',uri=True)
  d.execute('pragma query_only=ON')
  need(d.execute('pragma integrity_check').fetchall()==[('ok',)],'integrity')
  need(not d.execute('pragma foreign_key_check').fetchall(),'fk')
  s=d.execute('select source from meta').fetchone()[0]
  key=q.parent.name
  if n==1:ids[key]=s
  need(ids[key]==s,'same source identity')
  need(d.execute('select generation,state from sessions').fetchall()==[(1,expected)],'session')
  need(d.execute('select generation,state,last_index from segments').fetchall()==[(1,expected,d.execute('select count(*) from observations').fetchone()[0])],'segment')
  k,w,b=d.execute('select count(*),count(witness_mono),sum(case when received_mono > witness_mono then 1 else 0 end) from observations').fetchone()
  need(k==w and not b,'witness')
  rows=d.execute('select record_index,received_mono,witness_mono from observations order by record_index').fetchall()
  need([x[0] for x in rows]==list(range(1,k+1)) and all(rows[i][1]>rows[i-1][1] and rows[i][2]>rows[i-1][2] for i in range(1,len(rows))),'index')
  d.close();count+=k;positive+=int(k>0)
  fd=os.open(q.with_suffix('.sqlite.writerlock'),os.O_RDWR|os.O_NOFOLLOW)
  try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);locks+=1
  finally:os.close(fd)
 need(locks==30,'released')
 need(te['new_durable_witnesses']==te['cumulative_witnesses']==et['cumulative_witnesses']==count and et['all_witnessed'] and te['actual_lane_count_with_new_witness']==positive,'reconciliation')
 if n<23:
  need(t['proof']=={'verified':True,'lanes':30,'sessions':30,'witnesses':count,'each_witness':positive==30,'blocked':0},'prior proof')
  need(t['outcome']==('TRANSIENT' if n==7 else 'NORMAL') and t['rc']==75 and te['restart_allowed'],'prior rotation')
  total+=count
 else:
  transport=[json.loads(l) for l in (e/'transport-failures-technical.jsonl').read_text().splitlines()]
  need(transport==[{'schema':'df-fr/safe-transport-failure/v1','category':'UNKNOWN_TRANSPORT','exception_class':'OTHER','close_kind':'NONE'}],'last transport')
  need(te['status']=='HOLD_SOURCE_OR_DURABILITY' and te['restart_allowed'] is False and et['restart']=='PREVENT_78' and t['outcome']=='HOLD' and t['proof']=={'verified':False} and t['rc']==78,'last hold')
  last={'closed_records':count,'durable_witnesses':count,'interrupted_lanes':30,'released_lane_locks':locks,'terminal_time_beijing':datetime.datetime.fromtimestamp(times[1]/10**9,datetime.timezone(datetime.timedelta(hours=8))).isoformat(),'transport_category':'UNKNOWN_TRANSPORT','underlying_cause':'UNKNOWN','rc':78}
 outcomes[t['outcome']]+=1
need(len(set(ids.values()))==30,'distinct lane identities')
print(json.dumps({'status':'PASS_INDEPENDENT_COLD_PARTIAL_TERMINAL_ONLY','actual_attempts':23,'actual_lane_databases':690,'checks':checks,'outcomes':dict(outcomes),'prior_closed_witness_records_not_unique_across_epoch':total,'last_hold':last,'economic_result':'NOT_EVALUATED','restart':'NOT_ALLOWED','no_market_output':True},sort_keys=True))

