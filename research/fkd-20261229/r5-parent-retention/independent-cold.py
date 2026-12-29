from pathlib import Path
import hashlib,json,sqlite3,decimal,math,csv,collections,os,zipfile,base64
from decimal import Decimal as D, ROUND_HALF_EVEN
decimal.getcontext().prec=60
R=Path('/home/northstarlab/df-fr-fkd-r5-parent-retention-20261229-private')
S=R.parent/'df-fr-fkd-openap-high52-20261229-private'
K=R.parent/'df-fr-ket-monthly-declared-profile-20261229-private'/'prepared-r5'
def sha(b):return hashlib.sha256(b).hexdigest()
def h(p):return sha(p.read_bytes())
def rb(n):return (R/n).read_bytes()
def obj(n):return json.loads(rb(n))
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def dig(x):return sha(canonical(x))
checks=0
def eq(a,b):
 global checks
 checks+=1
 assert a==b,(a,b)
def num(a,b):
 global checks
 checks+=1
 assert math.isclose(float(a),float(b),abs_tol=2e-11,rel_tol=2e-10),(a,b)
def check(v):eq(bool(v),True)
protocol=obj('protocol.json'); lock=obj('prelock.json'); summary=obj('receipt.json')
pin=h(R/'protocol.json')
eq(lock['protocol_sha256'],pin);eq(lock['script_sha256'],h(R/'run.py'))
eq(protocol['data_mode'],'SYNTHETIC_ONLY')
eq(summary['source_contract_sha256'],pin);eq(summary['protocol_sha256'],pin)
eq(h(K/'source-map.json'),protocol['runtime_source_map_sha256'])
wheel,=list((K/'actual-run/dist').glob('df_fr_runtime*.whl'));eq(h(wheel),protocol['runtime_wheel_sha256'])
expected={p[4:]:s for p,s in json.loads((K/'source-map.json').read_bytes())['new'].items() if p.startswith('src/df_fr_runtime/')}
site=R/'venv/lib/python3.12/site-packages';eq(len(expected),75)
for p,s in expected.items():eq(h(site/p),s)
record,=list(site.glob('df_fr_runtime-*.dist-info/RECORD'))
rc=0
for name,digest,n in csv.reader(record.read_text().splitlines()):
 if not digest:continue
 p=(site/name).resolve();check(p.is_relative_to(R/'venv'));b=p.read_bytes()
 eq(digest,'sha256='+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip('='));eq(int(n),len(b));rc+=1
# identify installed actual version via metadata rather than execution
meta=list(site.glob('df_fr_runtime-*.dist-info/METADATA'));eq(len(meta),1)
version=next(x[9:] for x in meta[0].read_text().splitlines() if x.startswith('Version: '))
eq(obj('wheel-receipt.json')['installed_source_files'],len(expected))
# direct readonly queries, do not call Worker or actual runner
def rows(db):
 with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as c:
  eq(c.execute('PRAGMA integrity_check').fetchall(),[('ok',)])
  eq(c.execute('PRAGMA application_id').fetchone()[0],0x44465231)
  eq(c.execute('PRAGMA user_version').fetchone()[0],1)
  eq(c.execute('PRAGMA foreign_key_check').fetchall(),[])
  eq([c.execute('select count(*) from '+t).fetchone()[0] for t in ('tasks','receipts','fixture_worker_claims','research_assets')],[2,2,2,0])
  q=c.execute('SELECT t.task_key,t.spec_sha,t.payload,t.state,r.result,r.result_sha,w.generation,w.claim_state FROM tasks t JOIN receipts r USING(task_key) JOIN fixture_worker_claims w USING(task_key) ORDER BY t.task_key').fetchall()
 return q
db=R/'task.sqlite';copy=R/'verification-copy.sqlite'
before=h(db);copy_before=h(copy);a=rows(db);b=rows(copy);eq(a,b)
eq(before,summary['db_sha256']);eq(copy_before,summary['verification_copy_sha256'])
out={}
for key,spec_sha,payload,state,rec_raw,rec_sha,generation,claim in a:
 spec=json.loads(payload); rec=json.loads(rec_raw); data=spec['data']; role=data['role']
 eq(state,'COMPLETED');eq(generation,1);eq(claim,'COMMITTED');eq(sha(payload),spec_sha);eq(canonical(spec),payload);eq(sha(rec_raw),rec_sha);eq(canonical(rec),rec_raw);eq(key,dig([spec['experiment_id'],spec['branch'],spec['run_id']]))
 eq(obj('private-'+role+'-profile.json'),data)
 eq(obj('private-'+role+'-status.json')['receipt'],rec)
 eq(obj('private-'+role+'-status.json')['state'],'COMPLETED')
 eq(obj(role+'-claim.json')['claim']['state'],'COMMITTED');eq(obj(role+'-claim.json')['claim']['generation'],1)
 eq(obj(role+'-worker.json')['attempted'],1)
 eq(obj(role+'-worker.json')['outcomes'][0]['task_key'],key)
 eq(obj(role+'-worker.json')['outcomes'][0]['status'],'COMMITTED')
 man=spec['manifest'];pf=man['profiles'][0];eq(obj(role+'-catalog.json'),man);eq(dig(man),spec['catalog_sha256']);eq(dig(pf),spec['profile_sha256']);eq(dig(data),pf['parameters']['capture_sha256'])
 chars=canonical(man);check(b'"ticks"' not in chars and b'"dictionary"' not in chars)
 ctx=data['context'] if role=='development' else data['lock']['context']
 eq(ctx['source']['source_contract_sha256'],pin);eq(ctx['source']['review_evidence_sha256'],pin);eq(ctx['source']['license_evidence_sha256'],pin)
 eq(ctx['source']['data_mode'],'SYNTHETIC_ONLY');eq(ctx['source']['sleeves'],protocol['sleeves']);eq(ctx['source']['cash_sleeve'],'ZERO');eq(ctx['source']['return_unit'],'MONTHLY_SIMPLE_TOTAL_RETURN_TICKS_1E4')
 eq(ctx['fee_bp'],protocol['cost_bp']);eq(ctx['initial_state'],'RESET_TO_EXPLICIT_CASH_PER_SEGMENT');eq(ctx['information_clock'],'PRECEDING_MONTH_LABEL_NOT_AVAILABILITY')
 eq(ctx['development_months'],list(range(200001,200004)));eq(ctx['observation_months'],list(range(200004,200007)))
 eq(ctx['kernel_sha256'],h(site/'df_fr_runtime/faber_kernel.py'))
 eq(ctx['kernel_sha256'],'8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697')
 months=protocol[role+'_months'];panel=data['panel'];eq(panel['months'],months);eq(panel['source_contract_sha256'],pin);eq(panel['availability'],'SYNTHETIC_LOGICAL_CLOCK_ONLY')
 eq(panel['ticks'],protocol[role+'_synthetic_ticks'])
 eq(panel['ticks'],obj('synthetic-'+role+'-raw.json'))
 eq(panel['raw_capture_sha256'],h(R/('synthetic-'+role+'-raw.json')))
 cap=obj(role+'-capture.json');eq(cap['scope'],'SYNTHETIC_ONLY');eq(cap['rows'],3);eq(cap['raw_capture_sha256'],panel['raw_capture_sha256'])
 cs=data['candidates'] if role=='development' else data['lock']['observation_candidates'];eq(len(cs),3)
 weights=[[D(1),D(0),D(0)],[D('0.5'),D('0.5'),D(0)],[D(0),D(0),D(1)]]
 names=['PARENT','CHILD','ZERO']
 z=rec['result'];eq(rec['result_sha256'],dig(z));eq(z['profile_sha256'],dig(data));eq(z['panel_sha256'],dig(panel));eq(z['lock_sha256'],dig(z['lock']))
 eq(rec['family'],'reviewed_declared_monthly_target_research_v1');eq(rec['source_sha256'],pin);eq(rec['first_availability'],'SYNTHETIC_LOGICAL_CLOCK_ONLY')
 eq(rec['decision_eligible'],False);eq(rec['real_execution_authorized'],False);eq(z['formal_qualification'],'NOT_EVALUATED');eq(z['real_orders'],0);eq(z['independent_financial_evidence'],'NOT_ESTABLISHED')
 eq(z['structural_candidate_count'],3);eq(z['unique_economic_paths'],3);eq(z['economics_evaluations'],9);eq(z['economic_period_steps'],27)
 ids=[]
 for c,name,w,r in zip(cs,names,weights,z['results']):
  body=c['body'];ids.append(c['id']);eq(c['id'],dig({'context_sha256':dig(ctx),'candidate':body}))
  eq(body['parent_id'],ids[0] if name=='CHILD' else None);eq(body['role'],{'PARENT':'BASELINE','CHILD':'CHILD','ZERO':'CASH_REFERENCE'}[name])
  text=body[role+'_targets']['dictionary'][0]
  eq(body['mechanism_sha256'],dig({'label':name,'source_sha256':pin,'weights':text}))
  for pos in ('development','observation'):
   target=body[pos+'_targets'];eq(target['indices'],[0]*3);eq(len(target['dictionary']),1)
   eq([D(v.split('/')[0])/D(v.split('/')[1]) for v in target['dictionary'][0]],w)
  eq(r['candidate_id'],c['id']);eq(r['behavioral_path_sha256'],dig({'context_sha256':dig(ctx),'role':role,'targets':body[role+'_targets']}))
  for f in (0,25,50):
   hold=[D(0)]*2+[D(1)];wealth=D(1);gross=D(1);peak=D(1);dd=D(0);turn=D(0);fees=D(0)
   for tick in panel['ticks']:
    drift=sum(abs(x-y) for x,y in zip(w,hold));cost=D(f)*drift/10000
    rts=[D(t)/10000 for t in tick]
    next_values=[wealth*(1-cost)*ww*(1+ret) for ww,ret in zip(w,rts)]
    new=sum(next_values);gross*=sum(ww*(1+ret) for ww,ret in zip(w,rts))
    hold=[v/new for v in next_values];wealth=new;peak=max(peak,wealth);dd=min(dd,wealth/peak-1);turn+=drift;fees+=cost
   metrics={'net_wealth':wealth,'net_log':wealth.ln(),'gross_wealth':gross,'gross_log':gross.ln(),'max_drawdown':dd,'gross_l1':turn,'fee_rate_sum':fees,'periods':3}
   for m,v in metrics.items():num(v,r['metrics'][str(f)][m])
 eq(z['lock']['observation_ids'],ids);eq(z['lock']['selection_mode'],'PREDECLARED_IDS_NOT_OUTCOME_SELECTION');eq(z['lock']['selection_evidence'],[])
 out[role]=(key,spec_sha,rec_sha,rec,data)
d=out['development'];o=out['observation'];eq(o[4]['parent'],{'task_key':d[0],'spec_sha256':d[1],'receipt_sha256':d[2],'result_sha256':d[3]['result_sha256'],'generation':1});eq(o[4]['lock'],d[3]['result']['lock'])
pre=obj('pre-observation-lock.json');eq(pre['task_key'],d[0]);eq(pre['status_sha256'],dig(obj('private-development-status.json')));eq(pre['lock_sha256'],d[3]['result']['lock_sha256'])
check((R/'pre-observation-lock.json').stat().st_mtime_ns <= (R/'synthetic-observation-raw.json').stat().st_mtime_ns)
proj=obj('private-projection.json');eq(len(proj['domains']),7);eq(len(proj['research_task_details']),2)
for q in proj['research_task_details']:
 eq(q['source_sha256'],pin);eq(q['first_availability'],'SYNTHETIC_LOGICAL_CLOCK_ONLY');eq(q['data_mode'],'SYNTHETIC_ONLY');eq(q['esa_granted'],False)
eq(obj('repeat-drain.json')['attempted'],0);eq(h(db),before);eq(h(copy),copy_before)
ids=d[3]['result']['lock']['observation_ids'];eq(ids,[summary['parent_id'],summary['child_id'],summary['cash_id']])
scores={}
for phase,z in [('development',d[3]['result']),('observation',o[3]['result'])]:
 vals={q['candidate_id']:q['metrics']['25']['net_log'] for q in z['results']};eq(vals,summary['synthetic_'+phase+'_net_log_25bp']);scores[phase]=vals
eq(scores['development'][ids[1]]>scores['development'][ids[2]]>scores['development'][ids[0]],True)
eq(scores['observation'][ids[0]]>scores['observation'][ids[2]]>scores['observation'][ids[1]],True)
receipt={'status':'PASS_LIMITED_INDEPENDENT_COLD_SYNTHETIC_R5_PARENT_RETENTION','checks':checks,'protocol_sha256':pin,'runtime_version':version,'wheel_sha256':protocol['runtime_wheel_sha256'],'db_sha256':before,'copy_sha256':copy_before,'record_checks':rc,'source_files':len(expected),'rows':6,'ticks':18,'paths':6,'fee_evaluations':18,'period_steps':54,'tasks':2,'committed_generation':1,'projection_domains':7,'reopen_db_equal':True,'parent_never_dev_winner_retained':True,'child_dev_win_obs_loss':True,'reviewer_worker_runs':0,'new_data_gets':0,'scope':'SYNTHETIC_ONLY_NO_FINANCIAL_EVIDENCE','limits':['artificial fixed targets, no autonomous strategy discovery','snapshot readback only, no real crash or market recovery','no actual data or qualification']}
os.umask(0o077)
with (R/'independent-cold.json').open('x') as f:json.dump(receipt,f,indent=2);f.write('\n')
print(json.dumps(receipt))

