"""Installed CLI integration with the actual public fixed URA reference, no experiments.""" 
import hashlib,json,os,shutil,subprocess,tempfile,unittest
from pathlib import Path
CLI=os.environ['DF_FR_TEST_CLI']
ROOT=Path(os.environ['DF_FR_TEST_URA_ROOT']) if 'DF_FR_TEST_URA_ROOT' in os.environ else None
PIN='d65003a8fe9f47f1d9b10e90997c7695f9c0bdb10edd65dc5a016fcecd318024'
MANIFEST='URA-LIVE-REFERENCE.json'

def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def call(*a):return subprocess.run([CLI,*map(str,a)],capture_output=True,timeout=10)
def rows(v):return {r['key']:r for d in v['domains'].values() for r in d}

@unittest.skipUnless(ROOT is not None,'Actual fixed URA fixture not mounted; set DF_FR_TEST_URA_ROOT explicitly')
class UraReference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=json.loads((ROOT/MANIFEST).read_text());cls.refs={**cls.m['base_files'],MANIFEST:PIN}
        for d in cls.m['additive_deltas']:cls.refs.update({d['asset_file']:d['asset_sha256'],d['evidence_file']:d['evidence_sha256']})
        cls.baseline={f:h(ROOT/f) for f in cls.refs}
        assert cls.baseline==cls.refs
    @classmethod
    def tearDownClass(cls):
        assert {f:h(ROOT/f) for f in cls.refs}==cls.baseline
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.local=Path(self.tmp.name)
    def ok(self,*a):
        r=call(*a);self.assertEqual(r.returncode,0,r.stderr);return json.loads(r.stdout)
    def denied(self,reason,*a):
        r=call(*a);self.assertEqual(r.returncode,2,r.stderr);self.assertEqual(r.stdout,b'');self.assertEqual(json.loads(r.stderr)['reason'],reason)
    def query(self,selector,root=ROOT):return self.ok('ura-reference',root,selector,'--manifest-sha256',PIN)
    def test_all_118_plus_2_actual_assets(self):
        base=[json.loads(l) for l in (ROOT/'URA-ASSETS.jsonl').read_text().splitlines()]
        delta=[json.loads(l) for d in self.m['additive_deltas'] for l in (ROOT/d['asset_file']).read_text().splitlines()]
        self.assertEqual((len(base),len(delta)),(118,2))
        for asset in base+delta:
            q=self.query(asset['asset_id']);self.assertEqual(q['asset'],asset)
            self.assertEqual((q['base_asset_count'],q['additive_asset_count']),(118,2))
            self.assertFalse(q['esa_granted']);self.assertFalse(q['real_execution_authorized'])
            self.assertFalse(q['task_admission']);self.assertFalse(q['registry_admission']);self.assertEqual(q['real_orders'],0)
    def test_actual_experiment_and_legacy_parity(self):
        q=self.query('X05')
        legacy=subprocess.run([os.sys.executable,str(ROOT/'lookup.py'),'X05'],capture_output=True,timeout=10,check=True)
        old=json.loads(legacy.stdout)
        self.assertEqual({k:q[k] for k in old},old)
        self.assertEqual(len(q['additive_assets']),2)
    def test_missing_wrong_pin_and_unknown_selector(self):
        r=call('ura-reference',ROOT,'X05');self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
        self.denied('MANIFEST_HASH_OR_PATH_MISMATCH','ura-reference',ROOT,'X05','--manifest-sha256','0'*64)
        self.denied('MANIFEST_PIN_REQUIRED','ura-reference',ROOT,'X05','--manifest-sha256','not-a-hash')
        self.denied('REFERENCE_NOT_FOUND','ura-reference',ROOT,'URA-NOT-IN-FIXED-DELIVERY','--manifest-sha256',PIN)
    def test_missing_manifest_and_mutated_copy(self):
        self.denied('MANIFEST_HASH_OR_PATH_MISMATCH','ura-reference',self.local,'X05','--manifest-sha256',PIN)
        for f in self.refs:
            dst=self.local/f;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/f,dst)
        p=self.local/'URA-ASSETS.jsonl';p.write_bytes(p.read_bytes()+b'\n')
        self.denied('REFERENCE_HASH_MISMATCH','ura-reference',self.local,'X05','--manifest-sha256',PIN)
        shutil.copyfile(ROOT/'URA-ASSETS.jsonl',p)
        m=self.local/MANIFEST;m.write_bytes(m.read_bytes()+b'\n')
        self.denied('MANIFEST_HASH_OR_PATH_MISMATCH','ura-reference',self.local,'X05','--manifest-sha256',PIN)
    def test_explicit_additive_pin_and_immutable_base(self):
        # Synthetic forward-compatibility fixture only; not a new research result.
        for f in self.refs:
            dst=self.local/f;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/f,dst)
        m=json.loads((self.local/MANIFEST).read_text());d=m['additive_deltas'][0]
        asset=json.loads((self.local/d['asset_file']).read_text().splitlines()[0])
        asset.update(asset_id='URA-SYNTHETIC-FUTURE-CONTROL',title='Synthetic compatibility control only',summary='Not a research result.')
        asset['content_hash']=hashlib.sha256(json.dumps({k:v for k,v in asset.items() if k!='content_hash'},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        e=json.loads((self.local/d['evidence_file']).read_bytes());e.update(new_asset_id=asset['asset_id'],new_asset_content_hash=asset['content_hash'])
        dest=self.local/'experiments/synthetic-compatibility-control';dest.mkdir()
        a=dest/'asset-delta.jsonl';a.write_text(json.dumps(asset)+'\n');b=dest/'evidence-delta.json';b.write_text(json.dumps(e))
        m['additive_deltas'].append({'asset_file':str(a.relative_to(self.local)),'asset_sha256':h(a),'evidence_file':str(b.relative_to(self.local)),'evidence_sha256':h(b),'result_commit':'0'*40})
        mf=self.local/MANIFEST;mf.write_text(json.dumps(m));pin=h(mf)
        q=self.ok('ura-reference',self.local,asset['asset_id'],'--manifest-sha256',pin)
        self.assertEqual(q['additive_asset_count'],3);self.assertEqual(q['asset']['title'],'Synthetic compatibility control only');self.assertFalse(q['esa_granted'])
        self.denied('REFERENCE_NOT_FOUND','ura-reference',ROOT,asset['asset_id'],'--manifest-sha256',PIN)
        e['esa_granted']=True;b.write_text(json.dumps(e));m['additive_deltas'][-1]['evidence_sha256']=h(b);mf.write_text(json.dumps(m))
        self.denied('DELTA_SCOPE','ura-reference',self.local,'X05','--manifest-sha256',h(mf))
        m['base_files']['URA-TRANSFER.md']='0'*64;mf.write_text(json.dumps(m))
        self.denied('BASE_ANCHOR_MISMATCH','ura-reference',self.local,'X05','--manifest-sha256',h(mf))
    def test_aggregate_read_only_separate(self):
        db=self.local/'runtime.db';self.ok('task-init',db);self.ok('registry-init',db);before=h(db)
        original=self.ok('runtime-status',db);q=self.ok('runtime-status',db,'--ura-root',ROOT,'--ura-manifest-sha256',PIN)
        self.assertEqual(set(q['domains']),set(original['domains']))
        self.assertEqual(rows(original)['rka'],rows(q)['rka'])
        self.assertEqual([rows(q)[x]['value'] for x in ('ura-base-assets','ura-additive-assets','ura-experiments')],[118,2,10])
        self.assertEqual(rows(q)['ura-execution']['value'],'RESEARCH_ONLY_NO_ESA')
        self.assertFalse(q['sources']['ura-reference']['registry_admission']);self.assertFalse(q['sources']['ura-reference']['esa_granted'])
        self.assertEqual(q['task_history'],[])
        self.assertEqual(rows(q)['qualified']['value'],0);self.assertEqual(rows(q)['real-orders']['value'],0)
        self.assertEqual(h(db),before)
        self.denied('URA_MANIFEST_PIN_REQUIRED','runtime-status',db,'--ura-root',ROOT)
        self.denied('MANIFEST_HASH_OR_PATH_MISMATCH','runtime-status',db,'--ura-root',ROOT,'--ura-manifest-sha256','a'*64)
        self.assertEqual(h(db),before)
if __name__=='__main__':unittest.main()
