"""New defined synthetic control invokes exact previously archived FR032 engine.
No old data/cases, no generated strategy, no real account or order."""
import hashlib,json,os,subprocess,unittest
from pathlib import Path
CLI=os.environ['DF_FR_TEST_CLI'];CORE=os.environ['DF_FR_CORE_CLI'];PYTHON=str(Path(CLI).with_name('python'))

def call(cli):return subprocess.run([cli,'native-virtual-control'],capture_output=True,timeout=20)

class VirtualControl(unittest.TestCase):
    def test_exact_archived_source_installed(self):
        r=subprocess.run([PYTHON,'-c','from importlib.util import find_spec;import hashlib,pathlib;print(hashlib.sha256(pathlib.Path(find_spec("df_fr_runtime.legacy.fr032_native").origin).read_bytes()).hexdigest())'],capture_output=True,timeout=5)
        self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout.strip(),b'c338bef0edba1f0881dca99188b373892e0bbf011765d19ba08a005ade88da61')
    def test_native_control_and_repeat_exact(self):
        a,b=call(CLI),call(CLI);self.assertEqual([a.returncode,b.returncode],[0,0],(a.stdout,a.stderr,b.stderr));self.assertEqual(a.stdout,b.stdout)
        r=json.loads(a.stdout);self.assertEqual(r['case_id'],'e9345519be7f4553eeecb791efcb876c543f3fa65dfd29b62f3e33920e0507d5');self.assertEqual(r['native_result_sha256'],'cdff30ef140143d600fab32fd8455590f56b92da159c2cde6ccb5adbe4a638e2');self.assertEqual(r['oracle_sha256'],'e01bb6e2e01eb3f122d8e46ba8375bc831a9a714323e426488249f7ed9cf16ae');self.assertEqual(r['bars'],120);self.assertEqual(r['independent_oracle_rows'],120);m=r['metrics'];self.assertEqual((m['submitted_orders'],m['fill_count'],m['partial_count'],m['zero_fill_cancels'],m['all_cancels']),(10,8,2,2,4));self.assertEqual(m['fee_quote'],'61.972');self.assertEqual(m['end_equity_at_synthetic_mark'],'99937.3615');self.assertEqual(r['real_orders'],0);self.assertEqual(r['real_market_requests'],0);self.assertFalse(r['strategy_qualified']);self.assertFalse(r['new_strategy_search']);self.assertEqual(r['simulated_open_orders'],0)
    def test_absent_native_refuses(self):
        r=call(CORE);self.assertEqual(r.returncode,2,r.stderr);self.assertEqual(r.stdout,b'');self.assertEqual(json.loads(r.stderr)['reason'],'NATIVE_DEPENDENCY_NOT_INSTALLED')

if __name__=='__main__':unittest.main()
