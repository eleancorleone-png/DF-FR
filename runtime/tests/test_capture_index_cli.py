"""Installed CLI metadata-only checks: previously built private index, no raw replay/build.""" 
import hashlib,json,os,sqlite3,subprocess,tempfile,unittest
from pathlib import Path
CLI=os.environ['DF_FR_TEST_CLI']
INDEX=Path(os.environ['DF_FR_TEST_CAPTURE_INDEX']) if 'DF_FR_TEST_CAPTURE_INDEX' in os.environ else None
PIN='e1b1fc3da3e4cb5a05c302a25dc2f582784483eaa58b6fb9a04ad8e494e44f99'
FREEZE_NS=1798333200000000000

def sha(path):
    with path.open('rb') as source:return hashlib.file_digest(source,'sha256').hexdigest()
def invoke(*args):return subprocess.run([CLI,*map(str,args)],capture_output=True,timeout=20)

@unittest.skipUnless(INDEX is not None,'Actual private capture metadata index not mounted; no automatic source lookup')
class CaptureCli(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert sha(INDEX)==PIN
        with sqlite3.connect(INDEX.resolve().as_uri()+'?mode=ro',uri=True) as c:
            c.execute('PRAGMA query_only=ON')
            cls.lo,cls.hi=c.execute('SELECT min(receive_ns),max(receive_ns) FROM message').fetchone()
    @classmethod
    def tearDownClass(cls):assert sha(INDEX)==PIN
    def ok(self,*a):
        r=invoke(*a);self.assertEqual(r.returncode,0,r.stderr);return json.loads(r.stdout)
    def rejected(self,*a):
        r=invoke(*a);self.assertEqual(r.returncode,2,r.stderr);self.assertEqual(r.stdout,b'')
        self.assertEqual(json.loads(r.stderr),{'status':'REFUSED','reason':'CAPTURE_INDEX_REJECTED','real_orders':0})
        self.assertNotIn(str(INDEX).encode(),r.stderr)
    def test_actual_before_and_end_and_after(self):
        for t,n,c,counts in ((self.lo-1,0,'BEFORE_CAPTURE',{'PF_ETHUSD':0,'PF_XBTUSD':0}),(self.hi,25000,'WITHIN_CAPTURE',{'PF_ETHUSD':8018,'PF_XBTUSD':16945}),(self.hi+1,25000,'AFTER_CAPTURE',{'PF_ETHUSD':8018,'PF_XBTUSD':16945})):
            out=self.ok('capture-index-asof',INDEX,t,'--index-sha256',PIN)
            self.assertEqual((out['messages'],out['coverage'],out['book_records_by_asset']),(n,c,counts))
            self.assertTrue(out['no_freshness_claim'])
    def test_wrong_missing_pin_and_freeze(self):
        self.rejected('capture-index-asof',INDEX,self.hi,'--index-sha256','0'*64)
        self.rejected('capture-index-asof',INDEX,FREEZE_NS,'--index-sha256',PIN)
        r=invoke('capture-index-asof',INDEX,self.hi);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
    def test_existing_output_refused_without_source_read(self):
        # Nonexistent source deliberately proves the wrapper does not run a new capture build.
        with tempfile.TemporaryDirectory() as d:
            absent=Path(d)/'absent.zip'
            self.rejected('capture-index-build',absent,INDEX)
            self.assertFalse(absent.exists())
        self.assertEqual(sha(INDEX),PIN)
if __name__=='__main__':unittest.main()
