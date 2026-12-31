import diagnostic as D, types, json, math, copy, tempfile, sqlite3, contextlib
n=0
def ck(v):
 global n
 assert v;n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,TypeError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
ck(D.classify(None,False,0,0,0,0)=='NO_COMPATIBLE_RISK_PLAN')
ck(D.classify(None,False,2,2,0,0)=='ALL_COMPATIBLE_RISK_UNKNOWN')
ck(D.classify(None,False,2,1,1,0)=='KNOWN_NONPOSITIVE_RISK_PLUS_UNKNOWN')
ck(D.classify(None,False,2,0,2,0)=='ALL_COMPATIBLE_RISK_NONPOSITIVE')
ck(D.classify('cash',False,2,0,1,1)=='POSITIVE_RISK_NOT_SELECTED')
ck(D.classify('cash',False,0,0,0,0)=='SELECTED_CASH_WITHOUT_POSITIVE_RISK')
ck(D.classify('risk',True,1,0,0,1)=='RISK_SELECTED')
reject(lambda:D.classify(None,False,1,0,0,1))
reject(lambda:D.classify(None,True,1,0,0,1))
for m,se,fee,want in [
 (-.1,.01,0,'NONPOSITIVE_RAW_MEAN'),
 (.01,.02,0,'MEAN_POSITIVE_BUT_SE_ADJUSTMENT_NONPOSITIVE'),
 (.003,.001,-.005,'COST_VETO_FIXED_SCORE'),
 (.01,.003,-.005,'POSITIVE_RANK'),
 (1e-18,0,0,'POSITIVE_ADJUSTED_MEAN_NO_COST_NUMERIC_BOUNDARY')]:
 ck(D.score_partition((1+fee)*(1+m-se)-1,m,se,fee)==want)
reject(lambda:D.score_partition(.1,.01,0,0))
ck(callable(D.build_pfr_custody().actual))
# Native source synthetic replay: no data source, mock local clocks only.
def make(lockcount):
 obs=D.mod(D.BASEOBS if lockcount==191 else D.PFROBS);native=obs.build_consumer(False)
 state=None;rows=[]
 for i in range(1,50+lockcount):
  rx=10000000+i*100000;closing=100+0.07*i+2*math.sin(i*.4)+1.3*math.cos(i*.13)
  v=f'{closing:.10f}';op=60000*i
  event={'session_id':'SYN-LOCAL','record_index':i,'received_mono_ns':rx,'open_ms':op,'event_ms':op+59999,'open':v,'high':f'{closing+0.5:.10f}','low':f'{closing-.5:.10f}','close':v,'base_qty':str(30+i%17),'source':'SYN-LOCAL','prior_witness':None if i==1 else rx-100000+10}
  native.time=types.SimpleNamespace(monotonic_ns=lambda:rx+5)
  out=native.advance(state,event);state=json.loads(json.dumps(out['state'],allow_nan=False));receipt=json.loads(json.dumps(out['receipt'],allow_nan=False))
  if i>=50:rows.append((i,state,receipt))
 return native,rows
for locks in (30,191):
 native,rows=make(locks)
 result=D.evaluate(rows,native,locks=locks)
 ck(result['locks']==locks and result['mature_reference_intervals']==locks-2 and result['pending_unscored']==2)
 ck(sum(result['exclusive_lock_reason_counts'].values())==locks)
 ck(result['lock_counts']['risk_target_locks']==sum(r['decision']['lock']['target'] for _,_,r in rows))
 ck(result['plan_counts']['all_plan_evaluations']==sum(len(r['decision']['lock']['candidates']) for _,_,r in rows))
 ck(result['proposal_counts']['attempts']==sum(len(r['decision']['proposal_attempts']) for _,_,r in rows))
 ck(result['causal_counterfactual']=='UNKNOWN_REQUIRES_PROSPECTIVE_B')
 ck(result['formal_qualification']=='NOT_EVALUATED')
 ck(not any(c in json.dumps(result) for c in rows[-1][1]['population']))
 ck(result['lock_counts']['positive_risky_rank_present_locks']==result['lock_counts']['risk_target_locks'])
 if locks==30:
  with tempfile.TemporaryDirectory() as td:
   p=D.pathlib.Path(td)/'fake.sqlite'
   with sqlite3.connect(p) as q:
    q.execute('CREATE TABLE commits(i INTEGER PRIMARY KEY,state TEXT,receipt TEXT)')
    q.executemany('INSERT INTO commits VALUES(?,?,?)',[(i,json.dumps(s),json.dumps(r)) for i,s,r in rows])
   b=p.read_bytes()
   with contextlib.closing(sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)) as q:
    q.execute('PRAGMA query_only=ON');q.execute('BEGIN')
    ck(D.from_query(q,native,locks)==result)
    q.rollback()
   ck(p.read_bytes()==b)
  bad=copy.deepcopy(rows);bad[-1][2]['decision']['mature_feedback']+=1
  reject(lambda:D.evaluate(bad,native,locks=locks))
  bad=copy.deepcopy(rows);bad[-1][1]['suitability'][next(iter(bad[-1][1]['suitability']))]='BOGUS'
  reject(lambda:D.evaluate(bad,native,locks=locks))
  bad=copy.deepcopy(rows);bad[-1][2]['decision']['lock']['target']=not bad[-1][2]['decision']['lock']['target']
  reject(lambda:D.evaluate(bad,native,locks=locks))
  reject(lambda:D.evaluate(rows[:-1],native,locks=locks))
print(json.dumps({'status':'PASS_NATIVE_LOCK_ATTRIBUTION_SYNTHETIC_ONLY','checks':n,'actual_reads':0,'actual_runs':0,'economic_values_output':0,'new_requests':0},sort_keys=True))
