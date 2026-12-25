"""D3 fixed synthetic store, immutable source observations, no live ingestion."""
import hashlib,importlib.util,json,os,sqlite3,stat,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PIN='1650ee4601354beaf566c72096f3ff9fdc5735f5335ea47d5901b2b5caa70609'
if hashlib.sha256((ROOT/'normalize.py').read_bytes()).hexdigest()!=PIN:raise ValueError('D2_PIN')
spec=importlib.util.spec_from_file_location('normalizer',ROOT/'normalize.py')
n=importlib.util.module_from_spec(spec);spec.loader.exec_module(n)
SERIES='D3_FIXED_SYNTHETIC_SPOT_1M_SYMBOL_UNSPECIFIED'
def need(x,m):
 if not x:raise ValueError(m)
def enc(x):return n.canonical(x)
def check_dir(p):
 need(p.is_absolute() and p.resolve()==p,'DIR_PATH')
 s=p.lstat();need(stat.S_ISDIR(s.st_mode) and s.st_uid==os.getuid() and stat.S_IMODE(s.st_mode)==0o700,'DIR_MODE')
def checked_file(p):
 check_dir(p.parent)
 s=p.lstat();need(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and stat.S_IMODE(s.st_mode)==0o600 and s.st_nlink==1,'FILE_MODE')
def connect(p,ro=False):
 checked_file(p)
 d=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,isolation_level=None) if ro else sqlite3.connect(p,isolation_level=None)
 d.execute('pragma foreign_keys=ON')
 if ro:d.execute('pragma query_only=ON')
 else:d.execute('pragma journal_mode=DELETE');d.execute('pragma synchronous=FULL')
 return d
def init(p):
 check_dir(p.parent);fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600);os.close(fd)
 d=connect(p)
 try:d.executescript("""
 CREATE TABLE source(fixture TEXT PRIMARY KEY,manifest BLOB NOT NULL,raw BLOB NOT NULL);
 CREATE TABLE bars(series TEXT NOT NULL,open_us INTEGER NOT NULL,canonical BLOB NOT NULL,PRIMARY KEY(series,open_us));
 CREATE TABLE observations(fixture TEXT NOT NULL,ordinal INTEGER NOT NULL,series TEXT NOT NULL,open_us INTEGER NOT NULL,record BLOB NOT NULL,PRIMARY KEY(fixture,ordinal),FOREIGN KEY(fixture) REFERENCES source(fixture),FOREIGN KEY(series,open_us) REFERENCES bars(series,open_us));
 """)
 finally:d.close()
def canonical_bar(row):
 need(row['available_us'] is None,'UNKNOWN_AVAILABILITY')
 return {'series':SERIES,'open_us':row['open_us'],'end_exclusive_us':row['end_exclusive_us'],'values':row['values'],'available_us':None}
def put_bar(d,bar):
 b=enc(bar);s,t=bar['series'],bar['open_us'];prev=d.execute('select canonical from bars where series=? and open_us=?',(s,t)).fetchall()
 if prev:need(prev==[(b,)],'BAR_CONFLICT');return 'REPLAY'
 d.execute('insert into bars values(?,?,?)',(s,t,b));return 'ADDED'
def expected(ids):
 sources=[]; bars={}; obs=[]
 for id in sorted(ids):
  need(id in n.FIXTURES,'FIXTURE')
  m,r=n.FIXTURES[id];sources.append((id,enc(m),enc(r)))
  for i,row in enumerate(n.normalize(m,r)):
   b=canonical_bar(row);key=(SERIES,b['open_us'])
   old=bars.setdefault(key,enc(b));need(old==enc(b),'BAR_CONFLICT')
   obs.append((id,i,SERIES,b['open_us'],enc(row)))
 return sources,[(s,t,b) for (s,t),b in sorted(bars.items())],obs
def audit(d):
 need(d.execute('pragma quick_check').fetchall()==[('ok',)],'INTEGRITY')
 need(not d.execute('pragma foreign_key_check').fetchall(),'FK')
 s=d.execute('select * from source order by fixture').fetchall()
 b=d.execute('select * from bars order by series,open_us').fetchall()
 o=d.execute('select * from observations order by fixture,ordinal').fetchall()
 es,eb,eo=expected([x[0] for x in s])
 need(s==es,'SOURCE_BIND');need(b==eb,'BAR_BIND');need(o==eo,'OBS_BIND')
 return s,b,o
def ingest(p,manifest,raw,phase=''):
 rows=n.normalize(manifest,raw);id=manifest['fixture_id']
 d=connect(p)
 try:
  d.execute('begin immediate');sources,_,_=audit(d)
  if id in {r[0] for r in sources}:d.commit();return 'REPLAY'
  d.execute('insert into source values(?,?,?)',(id,enc(manifest),enc(raw)))
  for i,row in enumerate(rows):
   b=canonical_bar(row);put_bar(d,b)
   d.execute('insert into observations values(?,?,?,?,?)',(id,i,SERIES,b['open_us'],enc(row)))
   if phase=='before' and i==0:os._exit(76)
  audit(d);d.commit()
  if phase=='after':os._exit(77)
  return 'COMMITTED'
 finally:d.close()
def ingest_fixed(p,id,phase=''):
 need(id in n.FIXTURES,'FIXTURE')
 return ingest(p,*n.FIXTURES[id],phase)
def inspect(p):
 d=connect(p,ro=True)
 try:
  d.execute('begin');s,b,o=audit(d)
  report={'series':SERIES,'source_manifest_count':len(s),'source_observation_count':len(o),'distinct_canonical_bar_count':len(b),'sources':{r[0]:json.loads(r[1])['unit'] for r in s},'bars':[json.loads(r[2]) for r in b],'logical_digest':n.digest([[list(r[:-1])+[json.loads(r[-1])] for r in b],[list(r[:-1])+[json.loads(r[-1])] for r in o],[[r[0],json.loads(r[1]),json.loads(r[2])] for r in s]])}
  return report
 finally:d.close()
if __name__=='__main__':
 try:
  if len(sys.argv)==3 and sys.argv[1]=='read':print(json.dumps(inspect(Path(sys.argv[2])),sort_keys=True))
  elif len(sys.argv)==5 and sys.argv[1]=='fixed-crash' and sys.argv[4] in ('before','after'):print(ingest_fixed(Path(sys.argv[2]),sys.argv[3],sys.argv[4]))
  else:sys.exit(2)
 except (ValueError,OSError,sqlite3.Error):print('{"status":"HOLD","reason":"READ_OR_BOUNDARY"}');sys.exit(2)
