"""Small read-only tests with installed runtime row/URA APIs and public metadata only."""
from pathlib import Path
import hashlib,json,shutil,subprocess,sys,tempfile,unittest
from df_fr_runtime.catalog import normalize,CatalogError
from df_fr_runtime.contract import ContractError
from ecb_reference_status import PINS,RAW_SHA,inventory

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'stage-b-ecb-clock-description-20261227'
URA_PIN='a525c01c4df2b2fe58047ccbc3486703d3c8279c88f78ac2d08bf6df8a1cf8f5'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

class Tests(unittest.TestCase):
    def test_actual_inventory(self):
        old={n:sha(SOURCE/n) for n in PINS}
        p=subprocess.run([sys.executable,'-B',str(HERE/'ecb_reference_status.py'),'inventory',str(SOURCE)],capture_output=True,text=True,check=True)
        self.assertEqual(p.stderr,'');d=json.loads(p.stdout)
        self.assertEqual(d['runtime_row_contract_version'],'0.5.6')
        self.assertEqual(d['total_reference_observations'],4611)
        self.assertEqual(d['source_series_count'],3)
        self.assertFalse(d['as_of_eligible'])
        self.assertEqual(d['raw_rows_read'],0)
        self.assertEqual(d['real_orders'],0)
        for sid,s in d['sources'].items():
            self.assertEqual(s['measurement_role'],'DAILY_INFORMATION_ONLY_REFERENCE_RATE')
            self.assertEqual(s['raw_sha256'],RAW_SHA)
            self.assertIsNone(s['first_published_at'])
            self.assertIsNone(s['retrieval_timestamp_utc'])
            self.assertIsNone(s['observed_date_bounds'])
            self.assertEqual(s['retrieval_date_utc'],'2026-12-27')
            self.assertNotEqual(s['read_at'],s['retrieval_date_utc'])
            self.assertIsNone(s['venue'])
            self.assertFalse(s['tradable'])
            self.assertFalse(s['decision_eligible'])
            self.assertFalse(s['execution_eligible'])
        for row in sum(d['domains'].values(),[]):
            self.assertEqual(set(row),{'key','label','value','unit','status','source'})
            self.assertIn(row['source'],d['sources'])
        self.assertEqual(old,{n:sha(SOURCE/n) for n in PINS})
    def test_wrong_and_missing_metapacket(self):
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            root=Path(tmp)
            for n in PINS:shutil.copyfile(SOURCE/n,root/n)
            (root/'result.json').write_bytes((root/'result.json').read_bytes()+b' ')
            r=subprocess.run([sys.executable,'-B',str(HERE/'ecb_reference_status.py'),'inventory',str(root)],capture_output=True,text=True)
            self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,'')
            self.assertEqual(json.loads(r.stderr)['reason'],'REFERENCE_METADATA_PIN_MISMATCH')
            (root/'result.json').unlink()
            r=subprocess.run([sys.executable,'-B',str(HERE/'ecb_reference_status.py'),'inventory',str(root)],capture_output=True,text=True)
            self.assertEqual(r.returncode,2);self.assertEqual(json.loads(r.stderr)['reason'],'REFERENCE_METADATA_UNAVAILABLE')
    def test_decision_refused_no_count_or_rows(self):
        p=subprocess.run([sys.executable,'-B',str(HERE/'ecb_reference_status.py'),'decision-view',str(SOURCE)],capture_output=True,text=True)
        self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,'')
        self.assertEqual(json.loads(p.stderr),{'status':'REFUSED','reason':'REFUSED_REFERENCE_ONLY_UNKNOWN_FIRST_AVAILABILITY','real_orders':0})
    def test_existing_synthetic_catalog_refuses_actual_public_metadata(self):
        with self.assertRaises((CatalogError,ContractError)):normalize((SOURCE/'acquisition-receipt.json').read_bytes())
    def test_actual_existing_ura_lookup(self):
        cli=Path(sys.executable).parent/'df-fr'
        r=subprocess.run([str(cli),'ura-reference',str(SOURCE/'ura-reference'),'URA-X02-ECB-CLOCK-20261227-1','--manifest-sha256',URA_PIN],capture_output=True,text=True,check=True)
        d=json.loads(r.stdout)
        self.assertEqual(d['base_asset_count'],118);self.assertEqual(d['additive_asset_count'],14)
        self.assertEqual(d['asset']['asset_id'],'URA-X02-ECB-CLOCK-20261227-1')
        self.assertIs(d['esa_granted'],False);self.assertIs(d['registry_admission'],False);self.assertIs(d['task_admission'],False)
        self.assertIs(d['real_execution_authorized'],False)
if __name__=='__main__':unittest.main(verbosity=2)
