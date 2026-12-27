"""Fresh synthetic normalized bar sources; not real market data or frozen data."""
import copy,json,hashlib,os,sqlite3,subprocess,tempfile,unittest
from pathlib import Path
CLI=os.environ['DF_FR_TEST_CLI']

def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def dig(x):return hashlib.sha256(enc(x)).hexdigest()

def source(id,unit='ms',instrument='SYNTHETIC.X',venue='SYNTHETIC.V',offset=0,available=True):
    m=1 if unit=='ms' else 1000
    rows=[]
    for i in (0,1):
        a=(offset+i*60000)*m;b=a+60000*m-1
        rows.append({'open':a,'close_inclusive':b,'available_at':b+1+2000*m if available else None,'ohlcv':['10.00','12.0','9','11.0','4.25']})
    return {'schema':'df-fr/synthetic-bar-source/v0.1','classification':'SYNTHETIC_FIXTURE','source_id':id,'series':{'venue':venue,'instrument':instrument,'interval_seconds':60},'unit':unit,'rows':rows,'rows_sha256':dig(rows)}

def invoke(*args):return subprocess.run([CLI,*map(str,args)],capture_output=True,timeout=10)

class Catalog(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.db=Path(self.temp.name)/'catalog.sqlite';self.ok('task-init',self.db);self.ok('catalog-init',self.db)
    def ok(self,*a):
        r=invoke(*a);self.assertEqual(r.returncode,0,r.stderr);return json.loads(r.stdout)
    def denied(self,why,*a):
        r=invoke(*a);self.assertEqual(r.returncode,2,r.stderr);self.assertEqual(r.stdout,b'');self.assertEqual(json.loads(r.stderr)['reason'],why)
    def write(self,o):
        p=Path(self.temp.name)/'src.json';p.write_bytes(enc(o));return p
    def ingest(self,o):return self.ok('catalog-ingest',self.db,self.write(o))
    def refuse_source(self,why,o):self.denied(why,'catalog-ingest',self.db,self.write(o))
    def view(self,s,t):return self.ok('catalog-observe',self.db,s,t)
    def counts(self):
        with sqlite3.connect(self.db) as c:return [c.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ('fixture_sources','fixture_bars','fixture_observations')]
    def test_ms_us_dedup_distinct_observations(self):
        a=self.ingest(source('a'));b=self.ingest(source('b','us'));self.assertEqual(a['series'],b['series']);self.assertEqual((a['new_canonical_bars'],b['new_canonical_bars']),(2,0));self.assertEqual(self.counts(),[2,2,4]);r=self.view(a['series'],123000000);self.assertEqual(r['visible_bar_count'],2);self.assertEqual(r['rows'][0]['bar']['ohlcv'],['10','12','9','11','4.25']);self.assertEqual(len(r['rows'][0]['available_observations']),2)
    def test_cross_asset_and_venue(self):
        a=self.ingest(source('a'));b=self.ingest(source('b',instrument='SYNTHETIC.Y'));c=self.ingest(source('c',venue='SYNTHETIC.W'));self.assertEqual(len({a['series'],b['series'],c['series']}),3);self.assertEqual(self.counts(),[3,6,6])
    def test_no_future_output(self):
        a=self.ingest(source('a'));x=self.view(a['series'],61000000);self.assertEqual(x['visible_bar_count'],0);self.assertEqual(x['rows'],[]);self.assertNotIn('unavailable_bar_count',x);self.assertEqual(self.view(a['series'],62000000)['visible_bar_count'],1)
    def test_unknown_never_imputed(self):
        a=self.ingest(source('unknown',available=False));self.assertEqual(self.view(a['series'],1000000000)['visible_bar_count'],0);self.ingest(source('known'));self.assertEqual(self.view(a['series'],123000000)['visible_bar_count'],2);r=self.view(a['series'],123000000)['rows'][0]['available_observations'];self.assertEqual([x['source_id'] for x in r],['known'])
    def test_source_replay_and_conflict(self):
        x=source('a');self.ingest(x);self.assertEqual(self.ingest(x)['status'],'REPLAY');x['rows'][0]['available_at']+=500;x['rows_sha256']=dig(x['rows']);self.refuse_source('SOURCE_ID_CONFLICT',x);self.assertEqual(self.counts(),[1,2,2])
    def test_bar_conflict_rolls_back(self):
        self.ingest(source('a'));b=source('b');b['rows'][1]['ohlcv'][3]='10';b['rows_sha256']=dig(b['rows']);self.refuse_source('BAR_CONFLICT',b);self.assertEqual(self.counts(),[1,2,2])
    def test_missing_bar_not_interpolated(self):
        a=self.ingest(source('a'));b=self.ingest(source('b',offset=180000));self.assertEqual(a['series'],b['series']);r=self.view(a['series'],310000000);self.assertEqual([x['bar']['open_us'] for x in r['rows']],[0,60000000,180000000,240000000])
    def test_hash(self):
        o=source('a');o['rows'][0]['ohlcv'][1]='13';self.refuse_source('SOURCE_HASH_MISMATCH',o);self.assertEqual(self.counts(),[0,0,0])
    def test_inclusive_time(self):
        o=source('a');o['rows'][0]['close_inclusive']+=1;o['rows_sha256']=dig(o['rows']);self.refuse_source('BAR_TIME_INCONSISTENT',o)
    def test_bad_unit(self):
        o=source('a');o['unit']='ns';self.refuse_source('UNIT_UNSUPPORTED',o)
    def test_invalid_available(self):
        o=source('a');o['rows'][0]['available_at']=59999;o['rows_sha256']=dig(o['rows']);self.refuse_source('AVAILABILITY_BEFORE_CLOSE',o)
    def test_ohlcv(self):
        o=source('a');o['rows'][0]['ohlcv'][1]='8';o['rows_sha256']=dig(o['rows']);self.refuse_source('OHLCV_INCONSISTENT',o)
    def test_scope(self):
        o=source('a');o['classification']='REAL';self.refuse_source('SOURCE_NOT_ENABLED',o)
    def test_subminute(self):
        o=source('a');o['series']['interval_seconds']=59;self.refuse_source('INVALID_INTERVAL',o)
    def test_corrupt_bar(self):
        a=self.ingest(source('a'))
        with sqlite3.connect(self.db) as c:c.execute('UPDATE fixture_bars SET bar_sha=?',('0'*64,))
        self.denied('STORED_BAR_MISMATCH','catalog-observe',self.db,a['series'],123000000)
    def test_corrupt_observation(self):
        a=self.ingest(source('a'))
        with sqlite3.connect(self.db) as c:c.execute('UPDATE fixture_observations SET obs_sha=?',('0'*64,))
        self.denied('STORED_OBSERVATION_MISMATCH','catalog-observe',self.db,a['series'],123000000)
    def test_no_duplicate_init(self):
        self.ingest(source('a'));self.assertEqual(self.ok('catalog-init',self.db)['status'],'ALREADY_INITIALIZED');self.assertEqual(self.counts(),[1,2,2])

if __name__=='__main__':unittest.main()
