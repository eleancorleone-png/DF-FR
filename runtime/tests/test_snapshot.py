"""New same-host verification snapshots, not actual cross-host failover."""
import hashlib,json,os,sqlite3,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;CLI=os.environ['DF_FR_TEST_CLI']

def invoke(*a):return subprocess.run([CLI,*map(str,a)],capture_output=True,timeout=12)

class Snapshot(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.dir=Path(self.tmp.name);self.db=self.dir/'orig.sqlite';self.bundle=self.dir/'bundle';self.restored=self.dir/'verified.sqlite';self.ok('task-init',self.db)
        self.a=self.ok('task-submit',self.db,ROOT/'fixtures/alpha.json')['task_key'];self.b=self.ok('task-submit',self.db,ROOT/'fixtures/beta.json')['task_key'];self.ok('task-run',self.db,self.a)
    def ok(self,*a):
        r=invoke(*a);self.assertEqual(r.returncode,0,r.stderr);return json.loads(r.stdout)
    def denied(self,reason,*a):
        r=invoke(*a);self.assertEqual(r.returncode,2,r.stderr);self.assertEqual(r.stdout,b'');self.assertEqual(json.loads(r.stderr)['reason'],reason)
    def snap(self):return self.ok('snapshot-create',self.db,self.bundle)
    def test_backup_verify_restore(self):
        a=self.snap();m=a['manifest'];b=self.ok('snapshot-verify',self.bundle);c=self.ok('snapshot-restore',self.bundle,self.restored);self.assertEqual(m,b['manifest']);self.assertEqual(m,c['manifest']);self.assertEqual(m['role'],'VERIFICATION_ONLY');self.assertEqual(hashlib.sha256(self.restored.read_bytes()).hexdigest(),m['sha256']);self.assertEqual(self.ok('task-status',self.restored,self.a)['state'],'COMPLETED');self.assertEqual(self.ok('task-status',self.restored,self.b)['state'],'PENDING')
    def test_original_continues_copy_remains_snapshot(self):
        before=self.snap()['manifest'];self.ok('task-run',self.db,self.b);self.ok('snapshot-restore',self.bundle,self.restored);self.assertEqual(self.ok('task-status',self.db,self.b)['state'],'COMPLETED');self.assertEqual(self.ok('task-status',self.restored,self.b)['state'],'PENDING');self.assertEqual(self.ok('snapshot-verify',self.bundle)['manifest'],before)
    def test_restore_refuses_runtime_writes(self):
        self.snap();self.ok('snapshot-restore',self.bundle,self.restored);sha=hashlib.sha256(self.restored.read_bytes()).hexdigest()
        self.denied('SNAPSHOT_READ_ONLY','task-run',self.restored,self.b);self.denied('SNAPSHOT_READ_ONLY','task-submit',self.restored,ROOT/'fixtures/alpha.json');self.denied('SNAPSHOT_READ_ONLY','registry-init',self.restored);self.denied('SNAPSHOT_READ_ONLY','worker-init',self.restored);self.denied('SNAPSHOT_READ_ONLY','catalog-init',self.restored)
        self.assertEqual(hashlib.sha256(self.restored.read_bytes()).hexdigest(),sha);self.ok('runtime-status',self.restored)
    def test_backup_refuses_copy_authority(self):
        self.snap();self.denied('SNAPSHOT_CANNOT_BE_AUTHORITY','snapshot-create',self.bundle/'snapshot.sqlite',self.dir/'newbundle')
    def test_no_overwrite(self):
        self.snap();before=hashlib.sha256((self.bundle/'snapshot.sqlite').read_bytes()).hexdigest();self.denied('DESTINATION_EXISTS','snapshot-create',self.db,self.bundle);self.assertEqual(before,hashlib.sha256((self.bundle/'snapshot.sqlite').read_bytes()).hexdigest());self.restored.write_bytes(b'keep');self.denied('DESTINATION_EXISTS','snapshot-restore',self.bundle,self.restored);self.assertEqual(self.restored.read_bytes(),b'keep')
    def test_tampered_manifest(self):
        self.snap();p=self.bundle/'manifest.json';m=json.loads(p.read_text());m['sha256']='0'*64;p.write_text(json.dumps(m));self.denied('SNAPSHOT_HASH_MISMATCH','snapshot-restore',self.bundle,self.restored);self.assertFalse(self.restored.exists())
    def test_tampered_snapshot(self):
        self.snap();p=self.bundle/'snapshot.sqlite';x=bytearray(p.read_bytes());x[-1]^=1;p.write_bytes(x);self.denied('SNAPSHOT_HASH_MISMATCH','snapshot-verify',self.bundle)
    def test_missing_manifest_refused(self):
        self.snap();(self.bundle/'manifest.json').unlink();self.denied('MANIFEST_UNAVAILABLE','snapshot-restore',self.bundle,self.restored);self.assertFalse(self.restored.exists())
    def test_extra_table_not_copied(self):
        with sqlite3.connect(self.db) as d:d.execute('CREATE TABLE unrelated(id INTEGER)')
        self.denied('UNSUPPORTED_SNAPSHOT_SCHEMA','snapshot-create',self.db,self.bundle);self.assertFalse(self.bundle.exists())
    def test_source_file_unchanged(self):
        sha=hashlib.sha256(self.db.read_bytes()).hexdigest();self.snap();self.assertEqual(hashlib.sha256(self.db.read_bytes()).hexdigest(),sha)

if __name__=='__main__':unittest.main()
