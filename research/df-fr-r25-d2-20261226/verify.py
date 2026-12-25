import importlib.util,hashlib,json,subprocess,sys
from datetime import datetime,timezone,timedelta
from pathlib import Path
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('norm',P/'normalize.py');n=importlib.util.module_from_spec(s);s.loader.exec_module(n)
checks={}
def yes(name,v):
    checks[name]=bool(v)
    if not v:raise AssertionError(name)
def reject(name,fn,why):
    try:fn()
    except ValueError as e:yes(name,str(e)==why)
    else:raise AssertionError(name+' accepted')
M=n.FIXTURES
out={k:n.normalize(*v) for k,v in M.items()}
yes('four_positives',len(out)==4 and all(len(v)==2 for v in out.values()))
yes('seam',out['ARCHIVE_PRE'][-1]['end_exclusive_us']==out['ARCHIVE_POST'][0]['open_us'])
def market(rows):return [(x['open_us'],x['end_exclusive_us'],x['values']) for x in rows]
yes('post_three_equivalent',market(out['ARCHIVE_POST'])==market(out['REST_DEFAULT'])==market(out['REST_MICROS']))
yes('distinct_provenance',len({v[0]['provenance_sha256'] for v in out.values()})==4)
base=datetime(1970,1,1,tzinfo=timezone.utc)
for k,m in [('ARCHIVE_PRE',datetime(2024,12,31,23,58,tzinfo=timezone.utc)),*[(i,datetime(2025,1,1,tzinfo=timezone.utc)) for i in ('ARCHIVE_POST','REST_DEFAULT','REST_MICROS')]]:
 for i,r in enumerate(out[k]):
  t=(m+timedelta(minutes=i)-base)//timedelta(microseconds=1)
  yes(k+'_'+str(i)+'_oracle',r['open_us']==t and r['end_exclusive_us']==t+60_000_000 and r['available_us'] is None)
  multiplier=1000 if r['raw_unit']=='ms' else 1
  yes(k+'_'+str(i)+'_raw',r['raw_open']*multiplier==t and (r['raw_close_inclusive']+1)*multiplier==t+60_000_000)
a,rows=M['ARCHIVE_POST'];pre,_=M['ARCHIVE_PRE'];b,br=M['REST_DEFAULT'];c,cr=M['REST_MICROS']
def modified(m,**kw):return dict(m,**kw)
reject('pre_wrong_unit',lambda:n.qualify(modified(pre,unit='us')),'UNIT_MISMATCH')
reject('post_wrong_unit',lambda:n.qualify(modified(a,unit='ms')),'UNIT_MISMATCH')
reject('rest_default_wrong_unit',lambda:n.qualify(modified(b,unit='us')),'UNIT_MISMATCH')
reject('rest_micros_wrong_unit',lambda:n.qualify(modified(c,unit='ms')),'UNIT_MISMATCH')
reject('rest_bad_header',lambda:n.qualify(modified(c,rest_header='MILLISECOND')),'REST_HEADER')
reject('missing_header',lambda:n.qualify(modified(c,rest_header=None)),'UNIT_MISMATCH')
reject('archive_has_rest_header',lambda:n.qualify(modified(a,rest_header='MICROSECOND')),'ARCHIVE_HEADER')
reject('cross_day',lambda:n.qualify(modified(pre,start_ms=1735689540000,end_exclusive_ms=1735689660000)),'ARCHIVE_DAY_RANGE')
reject('bad_day',lambda:n.qualify(modified(a,archive_day='2025-02-29')),'ARCHIVE_DAY')
reject('unsupported_market',lambda:n.qualify(modified(a,market='um')),'SCOPE')
reject('unknown_source',lambda:n.qualify(modified(a,source='OTHER')),'SOURCE')
reject('real_scope',lambda:n.qualify(modified(a,kind='REAL')),'SCOPE')
reject('rest_archive_day',lambda:n.qualify(modified(b,archive_day='2025-01-01')),'REST_ARCHIVE_DAY')
reject('unknown_fixture',lambda:n.normalize(modified(a,fixture_id='UNKNOWN'),rows),'UNPINNED_FIXTURE')
reject('substituted_manifest',lambda:n.normalize(modified(a,rows_sha256='0'*64),rows),'MANIFEST_BIND')
reject('wrong_source_payload',lambda:n.normalize(a,br),'PAYLOAD_BIND')
# Verify inherited parser independently, after provenance layer. These are purely synthetic diagnostic inputs.
def changed(rows,i,j,v):x=[r.copy() for r in rows];x[i][j]=v;return x
reject('bad_precision',lambda:n.parse_validated(a,br,'us'),'TIMESTAMP_OR_PRECISION')
reject('bad_close',lambda:n.parse_validated(a,changed(rows,0,6,rows[0][6]+1),'us'),'TIMESTAMP_OR_PRECISION')
reject('duplicate_time',lambda:n.parse_validated(a,[rows[0],rows[0]],'us'),'TIMESTAMP_OR_PRECISION')
reject('reordered',lambda:n.parse_validated(a,list(reversed(rows)),'us'),'TIMESTAMP_OR_PRECISION')
reject('gap',lambda:n.parse_validated(a,changed(rows,1,0,rows[1][0]+60000000),'us'),'TIMESTAMP_OR_PRECISION')
reject('bad_integer_bool',lambda:n.parse_validated(a,changed(rows,0,0,True),'us'),'INT_SCHEMA')
reject('bad_integer_decimal',lambda:n.parse_validated(a,changed(rows,0,0,1.0),'us'),'INT_SCHEMA')
r=out['ARCHIVE_POST'][0];e=r['end_exclusive_us']
yes('availability_unknown',not n.eligible(r,e+1,None))
yes('availability_before_close',not n.eligible(r,e+1,e-1))
yes('decision_before_availability',not n.eligible(r,e,e+1))
yes('known_at_decision',n.eligible(r,e+1,e+1))
yes('bool_not_timestamp',not n.eligible(r,True,e))
x=subprocess.run([sys.executable,'-I','-B',str(P/'normalize.py'),'fixtures'],check=True,capture_output=True,text=True)
report=json.loads(x.stdout);yes('entrypoint_exact',report['normalized_sha256']==n.digest(out))
print(json.dumps({'status':'PASS_SCOPED_SYNTHETIC_UNIT_QUALIFICATION','checks':checks,'count':len(checks),'entrypoint':report,'source_parser_reused':'FR009 pinned pure AST only','real_market_requests':0,'formal_M1_M6_M9':'HOLD'},sort_keys=True))
