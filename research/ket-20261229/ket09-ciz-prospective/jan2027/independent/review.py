import sys,hashlib,json,zipfile,csv,io,datetime,stat
from fractions import Fraction as F
from pathlib import Path
p=Path(sys.argv[1]); kernel=Path(sys.argv[2]); q=p/'jan2027-target-lock'
checks=0;errors=[]
def ck(k,x):
 global checks
 checks+=1
 if not x:errors.append(k)
def sha(b):return hashlib.sha256(b).hexdigest()
def can(o):return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def get(path,h,z):
 b=path.read_bytes();ck('pin_'+path.name,sha(b)==h and len(b)==z);ck('private_mode_'+path.name,stat.S_IMODE(path.stat().st_mode)==0o600 and not path.is_symlink());return b
def utc(t):return datetime.datetime.fromisoformat(t.replace('Z','+00:00'))
try:
 z=get(p/'actual/source.zip','33f09b685ca024356d8240c4e9c7be3d4c445687a275714b9b94d64aefbb1ad1',119077)
 a=json.loads(get(p/'actual/receipt.json','167ce6fa5368ca661fb562abd3a405b068299a6ca66e0e8cb9fe23831c893251',1932))
 lock_raw=get(q/'jan-targets-private.json','19fd72f678a851c904f288c8db70c6b5fee807c18a2dadbe15e4d525d20da03e',1943);lock=json.loads(lock_raw)
 r=json.loads(get(q/'receipt.json','2a6a3f9abd3708a11eae5cfe4dc6055642bff0975e58300fd46409daf6c99faa',1684))
 ck('compiler',sha((p/'ket09_target_compiler_final.py').read_bytes())==r['compiler_sha256']==lock['compiler_sha256']=='977e5e0761d8fdbd6b4717b6678ccfc2b68e1ee02f12aee0555a62ecdee005a3')
 ck('kernel',sha(kernel.read_bytes())==r['kernel_sha256']==lock['kernel_sha256']=='8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697')
 ck('protocol_sha',sha((p/'protocol-pre-acquisition.json').read_bytes())==a['protocol_sha256']==r['protocol_sha256']==lock['protocol_sha256']=='264df39e32bc244d863a824fb5ab31ed3c50ea3236c038cde3e95fda5613ec74')
 ck('protocol_commit',a['protocol_commit']==r['protocol_commit']==lock['protocol_commit']=='c067a94e545998b633b2105041066ae6e92a3633' and a['protocol_blob']==r['protocol_blob']==lock['protocol_blob']=='ef09b2d83846d3964e2240467370bcb94ab1e585')
 ck('source_receipt_identity',a['attempted']==a['request_count_max']==1 and a['http_status']==200 and a['target_locks']==a['score_calls']==0 and a['latest_month']==202610 and a['section']=='Average Value Weighted Returns -- Monthly')
 ck('source_binding',lock['source']==r['source'] and r['source']['source_sha256']==a['raw_sha256']==sha(z) and r['source']['receipt_sha256']==sha((p/'actual/receipt.json').read_bytes()) and r['source']['source_bytes']==a['bytes']==len(z) and r['source']['url']==a['url'])
 deadline=utc('2027-01-01T00:00:00+00:00');acq=utc(a['received_utc']);start=utc(r['actual_lock_started_utc']);finish=utc(r['actual_lock_finished_utc'])
 ck('timestamp_order',utc(a['start_utc'])<=acq<=utc(a['end_utc'])<=start<=finish<deadline)
 ck('timestamp_binding',acq==utc(lock['source']['actual_acquisition_utc']) and start==utc(lock['target_lock_started_utc']) and deadline==utc(lock['deadline_utc'])==utc(r['deadline_utc']))
 feature_months=[202511,202512]+list(range(202601,202611));rows=[];table=False;header=False;last=0
 with zipfile.ZipFile(io.BytesIO(z)) as f:
  entries=f.infolist();ck('zip member',len(entries)==1 and entries[0].filename==a['member_name'] and entries[0].file_size==a['member_bytes'] and f'{entries[0].CRC:08x}'==a['member_crc32'])
  with io.TextIOWrapper(f.open(entries[0]),encoding='utf-8-sig',newline='') as lines:
   for line in lines:
    if not table:
     if line.strip().lower()=='average value weighted returns -- monthly':table=True
     continue
    label=line.split(',',1)[0].strip()
    if not header:
     if not line.strip():continue
     names=next(csv.reader([line]));ck('header',not names[0].strip() and [v.strip() for v in names[1:]]==a['columns']);header=True;continue
    if not (label.isdigit() and len(label)==6):
     if last:break
     continue
    month=int(label);ck('monotone_label',last<month and 1<=month%100<=12);last=month
    if month>202610:break
    if month<202511:continue
    values=next(csv.reader([line]));ck('feature_width',len(values)==11)
    vals=[F(v.strip()) for v in values[1:]]
    ck('feature_domain',len(vals)==10 and all(v not in (F('-99.99'),F(-999)) and v>-100 for v in vals))
    rows.append((month,[1+v/100 for v in vals]))
 ck('exact_features',[m for m,_ in rows]==feature_months==lock['feature_months'] and len(rows)==r['feature_month_count']==12)
 ck('sentinel_distinct',lock['feature_cutoff']==r['feature_cutoff']==202610 and lock['score_sentinel_observation_label']==r['score_sentinel_observation_label']==202611 and lock['target_month']==r['target_month']==202701)
 # Independent exact compounding; no return scoring or outcome access.
 scores=[]
 for j in range(10):
  x=F(0)
  for window in (1,3,6,9,12):
   v=F(1)
   for _,gross in rows[-window:]:v*=gross[j]
   x+=v-1
  scores.append(x/5)
 k=sorted(range(10),key=lambda j:(-scores[j],j))
 seed='DF-FR-KET09-CIZ-RANK-BLIND-2027-V1';ck('neutral_seed',lock['neutral_seed']==seed)
 neutral=sorted(range(10),key=lambda j:(sha((seed+'|202701|'+str(j)).encode()),j))
 t=lock['targets'];ck('knowledge_rank',t['ranks']['K']==k);ck('blind_rank',t['ranks']['N']==neutral)
 ck('initial_state',t['states']['K_hold5']==sorted(k[:3]) and t['states']['N_hold5']==sorted(neutral[:3]))
 expected={'K_strict':k[:3],'K_hold5':k[:3],'N_strict':neutral[:3],'N_hold5':neutral[:3],'EW':list(range(10))}
 ck('five_slots',set(expected)==set(t['target_weights']) and r['policy_slots']=={'K':2,'N':2,'EW_reference':1})
 for name,selected in expected.items():
  weights=t['target_weights'][name];denom=len(selected)
  ck('weight_vector',len(weights)==10 and weights==[f'1/{denom}' if j in selected else '0/1' for j in range(10)] and sum(map(F,weights))==1)
 ck('scope',lock['decision_eligible'] is False and lock['real_execution_authorized'] is False and r['source_value_rows_public']==r['target_weights_public']==r['outcome_reads']==r['economic_runs']==r['new_source_gets']==r['real_orders']==0)
 ck('unknown_availability',r['historical_first_publication']=='UNKNOWN' and lock['source']['source_release_time']=='UNKNOWN')
 ck('lock_identity',can(lock)==lock_raw and sha(lock_raw)==r['target_lock_sha256'] and len(lock_raw)==r['private_lock_bytes'])
 ck('immutability',sha((p/'actual/source.zip').read_bytes())==sha(z) and sha((q/'jan-targets-private.json').read_bytes())==sha(lock_raw))
 print(json.dumps({'status':'PASS_SCOPED_JAN_TARGET_LOCK_INDEPENDENT' if not errors else 'HOLD_MISMATCH','checks':checks,'mismatches':errors,'feature_months':len(rows),'policy_slots':5,'risk_sleeves':10,'private_lock_sha256':sha(lock_raw),'actual_receipt_sha256':sha((q/'receipt.json').read_bytes()),'actual_acquisition_utc':a['received_utc'],'actual_lock_finished_utc':r['actual_lock_finished_utc'],'scope':'Independent exact rational feature compounding and SHA blind rank; 12 permitted feature rows parsed locally only, no returns/weights/ranks disclosed, prospective target lock before deadline, not an outcome, no scorer, Worker, GET, account, qualification or trade. Historic row availability UNKNOWN; actual dated receipt checked, not independent external timestamp attestation.'},sort_keys=True))
except Exception:
 print(json.dumps({'status':'HOLD_EXCEPTION','checks':checks,'mismatches':errors}));sys.exit(1)
sys.exit(bool(errors))

