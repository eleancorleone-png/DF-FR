# Public portability copy: only the original machine's absolute R path was replaced; the actual executed original remains locally retained.
from pathlib import Path
import hashlib,json,sqlite3,decimal,math,csv,collections,os,zipfile,base64
from decimal import Decimal as D, ROUND_HALF_EVEN
import duckdb
decimal.getcontext().prec=60
R=Path(__file__).resolve().parent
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
lock1=obj('prelock-r1.json');eq(lock1['protocol_sha256'],pin);eq(lock1['script_sha256'],h(R/'run-r1.py'));eq(lock1['original_prelock_sha256'],h(R/'prelock.json'));eq(lock1['original_script_sha256'],h(R/'run.py'));eq(lock1['development_profile_sha256'],h(R/'private-development-profile.json'));eq(lock1['development_catalog_sha256'],h(R/'development-catalog.json'))
eq(h(S/'source.parquet'),protocol['input_sha256']);eq(h(S/'protocol.md'),protocol['source_license_evidence_sha256'])
eq(protocol['input_sha256'],'1c3f424e8b5839226d88b856daed888567f7e5d760a47fc4849ebc65ecd04c93')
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
con=duckdb.connect(':memory:',config={'threads':1,'memory_limit':'128MB','autoload_known_extensions':'false','autoinstall_known_extensions':'false'})
# no new GET; one exact source for already-completed historical segments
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
 eq(ctx['source']['source_contract_sha256'],pin);eq(ctx['source']['review_evidence_sha256'],protocol['external_ura_asset_canonical_sha256']);eq(ctx['source']['license_evidence_sha256'],protocol['source_license_evidence_sha256'])
 eq(ctx['source']['data_mode'],'EXPOSED_HISTORICAL_REVIEWED');eq(ctx['source']['sleeves'],protocol['sleeves']);eq(ctx['source']['cash_sleeve'],'ZERO');eq(ctx['source']['return_unit'],protocol['runtime_unit'])
 eq(ctx['fee_bp'],protocol['cost_bp']);eq(ctx['initial_state'],'RESET_TO_EXPLICIT_CASH_PER_SEGMENT');eq(ctx['information_clock'],'PRECEDING_MONTH_LABEL_NOT_AVAILABILITY')
 eq(ctx['development_months'],list(range(199001,199007)));eq(ctx['observation_months'],list(range(199007,199013)))
 eq(ctx['kernel_sha256'],h(site/'df_fr_runtime/faber_kernel.py'))
 eq(ctx['kernel_sha256'],'8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697')
 months=protocol[role+'_months'];panel=data['panel'];eq(panel['months'],months);eq(panel['source_contract_sha256'],pin);eq(panel['availability'],'EXPOSED_HISTORICAL_FIRST_AVAILABILITY_UNKNOWN')
 sql="SELECT year(date),month(date),day(date),port,CAST(ret AS VARCHAR),Nlong,Nshort FROM read_parquet(?) WHERE signalname='RealizedVol' AND year(date)=1990 AND month(date) BETWEEN ? AND ? AND port IN ('01','02','03','04','05')"
 rr=con.execute(sql,[str(S/'source.parquet'),months[0]%100,months[-1]%100]).fetchall()
 ticks={};raw={};days=collections.defaultdict(set);errs=[]
 for y,m,d,p,v,n,s in rr:
  ym=100*y+m;k=(ym,p);check(k not in ticks);check(n>0 and int(n)==n and s==0)
  r=D(v);check(r.is_finite() and r>D(-100))
  t=int((r*100).quantize(D(1),rounding=ROUND_HALF_EVEN));ticks[k]=t
  e=D(t)/10000-r/100;errs.append(e);days[ym].add(d)
  raw[(ym,p)]=(f'{y:04d}-{m:02d}-{d:02d}',r,n,s)
 eq(len(rr),30);eq(set(ticks),{(m,f'{g:02d}') for m in months for g in range(1,6)})
 for d in days.values():eq(len(d),1)
 eq(panel['ticks'],[[ticks[m,f'{g:02d}'] for g in range(1,6)]+[0] for m in months])
 saved=obj('private-'+role+'-raw.json');eq(len(saved),30)
 for m,p,r,n,s in saved:
  k=(int(m[:4])*100+int(m[5:7]),p);eq((m,D(r),n,s),raw[k])
 eq(panel['raw_capture_sha256'],h(R/('private-'+role+'-raw.json')))
 cap=obj(role+'-capture.json');eq(cap['rows'],30);eq(cap['raw_capture_sha256'],panel['raw_capture_sha256'])
 eq(D(cap['min_quantization_error']),min(errs));eq(D(cap['max_quantization_error']),max(errs));eq(D(cap['max_abs_error']),max(map(abs,errs)));check(max(map(abs,errs))<=D('0.00005'))
 cs=data['candidates'] if role=='development' else data['lock']['observation_candidates'];eq(len(cs),7)
 weights=[[D(int(j==i)) for j in range(6)] for i in range(5)]+[[D('0.2')]*5+[D(0)],[D(0)]*5+[D(1)]]
 names=['Q01','Q02','Q03','Q04','Q05','EW5','ZERO']
 z=rec['result'];eq(rec['result_sha256'],dig(z));eq(z['profile_sha256'],dig(data));eq(z['panel_sha256'],dig(panel));eq(z['lock_sha256'],dig(z['lock']))
 eq(rec['family'],'reviewed_declared_monthly_target_research_v1');eq(rec['source_sha256'],pin);eq(rec['first_availability'],'UNKNOWN')
 eq(rec['decision_eligible'],False);eq(rec['real_execution_authorized'],False);eq(z['formal_qualification'],'NOT_EVALUATED');eq(z['real_orders'],0);eq(z['independent_financial_evidence'],'NOT_ESTABLISHED')
 eq(z['structural_candidate_count'],7);eq(z['unique_economic_paths'],7);eq(z['economics_evaluations'],21);eq(z['economic_period_steps'],126)
 ids=[]
 for c,name,w,r in zip(cs,names,weights,z['results']):
  body=c['body'];ids.append(c['id']);eq(c['id'],dig({'context_sha256':dig(ctx),'candidate':body}))
  eq(body['parent_id'],None);eq(body['role'],'CASH_REFERENCE' if name=='ZERO' else 'BASELINE')
  text=body[role+'_targets']['dictionary'][0]
  eq(body['mechanism_sha256'],dig({'label':name,'source_sha256':pin,'weights':text}))
  for pos in ('development','observation'):
   target=body[pos+'_targets'];eq(target['indices'],[0]*6);eq(len(target['dictionary']),1)
   eq([D(v.split('/')[0])/D(v.split('/')[1]) for v in target['dictionary'][0]],w)
  eq(r['candidate_id'],c['id']);eq(r['behavioral_path_sha256'],dig({'context_sha256':dig(ctx),'role':role,'targets':body[role+'_targets']}))
  for f in (0,25,50):
   hold=[D(0)]*5+[D(1)];wealth=D(1);gross=D(1);peak=D(1);dd=D(0);turn=D(0);fees=D(0)
   for tick in panel['ticks']:
    drift=sum(abs(x-y) for x,y in zip(w,hold));cost=D(f)*drift/10000
    rts=[D(t)/10000 for t in tick]
    next_values=[wealth*(1-cost)*ww*(1+ret) for ww,ret in zip(w,rts)]
    new=sum(next_values);gross*=sum(ww*(1+ret) for ww,ret in zip(w,rts))
    hold=[v/new for v in next_values];wealth=new;peak=max(peak,wealth);dd=min(dd,wealth/peak-1);turn+=drift;fees+=cost
   metrics={'net_wealth':wealth,'net_log':wealth.ln(),'gross_wealth':gross,'gross_log':gross.ln(),'max_drawdown':dd,'gross_l1':turn,'fee_rate_sum':fees,'periods':6}
   for m,v in metrics.items():num(v,r['metrics'][str(f)][m])
 eq(z['lock']['observation_ids'],ids);eq(z['lock']['selection_mode'],'PREDECLARED_IDS_NOT_OUTCOME_SELECTION');eq(z['lock']['selection_evidence'],[])
 out[role]=(key,spec_sha,rec_sha,rec,data)
con.close()
d=out['development'];o=out['observation'];eq(o[4]['parent'],{'task_key':d[0],'spec_sha256':d[1],'receipt_sha256':d[2],'result_sha256':d[3]['result_sha256'],'generation':1});eq(o[4]['lock'],d[3]['result']['lock'])
pre=obj('pre-observation-lock.json');eq(pre['task_key'],d[0]);eq(pre['status_sha256'],dig(obj('private-development-status.json')));eq(pre['lock_sha256'],d[3]['result']['lock_sha256'])
check((R/'pre-observation-lock.json').stat().st_mtime_ns <= (R/'private-observation-raw.json').stat().st_mtime_ns)
proj=obj('private-projection.json');eq(len(proj['domains']),7);eq(len(proj['research_task_details']),2)
for q in proj['research_task_details']:
 eq(q['source_sha256'],pin);eq(q['first_availability'],'UNKNOWN');eq(q['data_mode'],'EXPOSED_HISTORICAL_REVIEWED');eq(q['esa_granted'],False)
eq(obj('repeat-drain.json')['attempted'],0);eq(h(db),before);eq(h(copy),copy_before)
receipt={'status':'PASS_LIMITED_INDEPENDENT_COLD_R5_ENGINEERING','checks':checks,'source_sha256':protocol['input_sha256'],'runtime_version':version,'wheel_sha256':protocol['runtime_wheel_sha256'],'db_sha256':before,'copy_sha256':copy_before,'record_checks':rc,'source_files':len(expected),'rows':60,'ticks':72,'paths':14,'fee_evaluations':42,'period_steps':252,'tasks':2,'committed_generation':1,'projection_domains':7,'reopen_db_equal':True,'primary_worker_runs_by_reviewer':0,'new_data_gets':0,'scope':'EXPOSED_HISTORICAL_ENGINEERING_NOT_FINANCIAL_EFFECTIVENESS','limits':['external URA reference only; installed URA220 not 232','capture order supported by file times and script, not original point-in-time archive proof','source aggregate author sleeves; underlying transaction costs and actual tradability unknown','no actual interrupted task tested']}
os.umask(0o077)
with (R/'independent-cold.json').open('x') as f:json.dump(receipt,f,indent=2);f.write('\n')
print(json.dumps(receipt))

