"""Installed 0.5.8 minimal reference overlay and legacy read-only compatibility."""
import hashlib,json,shutil,subprocess,tempfile,unittest
from pathlib import Path
from df_fr_runtime import __version__
from df_fr_runtime.projection import _merge_reference,ProjectionError
from df_fr_runtime.reference_status import PINS,ReferenceError,decision_view

HERE=Path(__file__).resolve().parent
WORK=HERE.parent
BASE=WORK/'stage-b-mature-feedback-engineering-20261227'
OLD=BASE/'venv/bin/df-fr'
NEW=HERE/'venv/bin/df-fr'
ORIG_DB=BASE/'feedback-engineering.sqlite'
META=WORK/'stage-b-ecb-clock-description-20261227'
PIN=PINS['result.json'][0]
URA=META/'ura-reference'
URAPIN='a525c01c4df2b2fe58047ccbc3486703d3c8279c88f78ac2d08bf6df8a1cf8f5'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def normalize_version_time(x):
    if isinstance(x,dict):
        return {k:('READ_AT' if k=='read_at' else 'RUNTIME_VERSION' if k=='runtime_version' else normalize_version_time(v)) for k,v in x.items()}
    if isinstance(x,list):return [normalize_version_time(v) for v in x]
    return x
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert __version__=='0.5.8'
        cls.original=sha(ORIG_DB)
        cls.tmp=tempfile.TemporaryDirectory(dir=HERE)
        cls.db=Path(cls.tmp.name)/'feedback-copy.sqlite'
        shutil.copyfile(ORIG_DB,cls.db)
        cls.before=sha(cls.db)
    @classmethod
    def tearDownClass(cls):
        assert sha(ORIG_DB)==cls.original and sha(cls.db)==cls.before==cls.original
        cls.tmp.cleanup()
    def call(self,cli,*args):
        return subprocess.run([str(cli),'runtime-status',str(self.db),*map(str,args)],capture_output=True,timeout=30)
    def ok(self,cli,*args):
        p=self.call(cli,*args);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(p.stderr,b'');return json.loads(p.stdout)
    def fail(self,reason,*args):
        p=self.call(NEW,*args);self.assertEqual(p.returncode,2,p.stderr);self.assertEqual(p.stdout,b'')
        self.assertEqual(json.loads(p.stderr)['reason'],reason)
    def test_legacy_exact_projection_except_version_and_read_at(self):
        old=self.ok(OLD);new=self.ok(NEW)
        self.assertEqual(old['runtime_version'],'0.5.7')
        self.assertEqual(new['runtime_version'],'0.5.8')
        self.assertEqual(canon(normalize_version_time(old)),canon(normalize_version_time(new)))
        self.assertFalse(any(k.startswith('ecb-') for k in new['sources']))
        self.assertEqual(old['task_history'],new['task_history'])
        old_ura=self.ok(OLD,'--ura-root',URA,'--ura-manifest-sha256',URAPIN)
        new_ura=self.ok(NEW,'--ura-root',URA,'--ura-manifest-sha256',URAPIN)
        self.assertEqual(canon(normalize_version_time(old_ura)),canon(normalize_version_time(new_ura)))
    def test_actual_reference_and_ura_coexist_no_other_changes(self):
        base=self.ok(NEW,'--ura-root',URA,'--ura-manifest-sha256',URAPIN)
        out=self.ok(NEW,'--ura-root',URA,'--ura-manifest-sha256',URAPIN,'--ecb-reference-root',META,'--ecb-reference-result-sha256',PIN)
        self.assertEqual(len(out['sources'])-len(base['sources']),3)
        refs={k:v for k,v in out['sources'].items() if k.startswith('ecb-')}
        self.assertEqual(len(refs),3)
        self.assertEqual(out['scope'],base['scope']+'_PLUS_SEPARATE_ECB_REFERENCE_METADATA_STATUS')
        n=0
        for k,rows in out['domains'].items():
            add=[x for x in rows if x['source'] in refs];n+=len(add)
            self.assertEqual([x for x in rows if x['source'] not in refs],base['domains'][k])
        self.assertEqual(n,9)
        self.assertEqual(sum(x['value'] for x in out['domains']['resources'] if x['source'] in refs),4611)
        for x in refs.values():
            self.assertFalse(x['tradable']);self.assertFalse(x['decision_eligible']);self.assertFalse(x['execution_eligible'])
            self.assertIsNone(x['first_published_at']);self.assertIsNone(x['retrieval_timestamp_utc'])
            self.assertEqual(x['retrieval_date_utc'],'2026-12-27')
            self.assertEqual(x['raw_hash_verification'],'ATTESTED_BY_PRIOR_ACQUISITION_AND_COLD_REVIEW_NOT_RAW_READ_HERE')
        self.assertEqual(out['task_history'],base['task_history'])
        self.assertEqual(out['research_task_details'],base['research_task_details'])
        self.assertEqual(out['sources']['ura-reference']['manifest_sha256'],URAPIN)
    def test_wrong_pair_wrong_result_and_wrong_metadata(self):
        self.fail('REFERENCE_RESULT_PIN_REQUIRED','--ecb-reference-root',META)
        self.fail('REFERENCE_RESULT_PIN_REQUIRED','--ecb-reference-result-sha256',PIN)
        self.fail('REFERENCE_RESULT_PIN_MISMATCH','--ecb-reference-root',META,'--ecb-reference-result-sha256','0'*64)
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            root=Path(tmp)
            for n in PINS:shutil.copyfile(META/n,root/n)
            (root/'result.json').write_bytes((root/'result.json').read_bytes()+b' ')
            self.fail('REFERENCE_METADATA_PIN_MISMATCH','--ecb-reference-root',root,'--ecb-reference-result-sha256',PIN)
            (root/'result.json').unlink()
            self.fail('REFERENCE_METADATA_UNAVAILABLE','--ecb-reference-root',root,'--ecb-reference-result-sha256',PIN)
    def test_collision_refusal_and_no_mutation(self):
        sources={'x':{'source_type':'prior'}}
        domains={'resources':[{'key':'prior','source':'x'}]}
        for overlay,reason in [
          ({'sources':{'x':{}},'domains':{'resources':[{'key':'new','source':'x'}]}},'REFERENCE_SOURCE_KEY_CONFLICT'),
          ({'sources':{'y':{}},'domains':{'resources':[{'key':'prior','source':'y'}]}},'REFERENCE_ROW_KEY_CONFLICT'),
          ({'sources':{'y':{}},'domains':{'resources':[{'key':'new','source':'x'}]}},'REFERENCE_OVERLAY_INVALID')]:
            before=canon([sources,domains])
            with self.assertRaisesRegex(ProjectionError,reason):_merge_reference(domains,sources,overlay)
            self.assertEqual(canon([sources,domains]),before)
        with self.assertRaisesRegex(ReferenceError,'REFUSED_REFERENCE_ONLY_UNKNOWN_FIRST_AVAILABILITY'):decision_view()

if __name__=='__main__':unittest.main(verbosity=2)
