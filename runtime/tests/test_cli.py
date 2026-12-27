"""New, tiny synthetic integration controls; does not replay archived experiments."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent.parent
CLI=os.environ["DF_FR_TEST_CLI"]

def call( action, path):
    return subprocess.run([CLI,action,str(path)],capture_output=True,timeout=5,check=False)

def rehash(o):
    o["source"]["sha256"]=hashlib.sha256(json.dumps(o["rows"],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")).hexdigest()

class Cli(unittest.TestCase):
    def setUp(self):
        self.o=json.loads((ROOT/"fixtures/alpha.json").read_text())
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
    def check_refusal(self,reason,mutate=None,raw=None):
        if mutate: mutate(self.o)
        p=Path(self.temp.name)/"input.json"
        p.write_bytes(raw if raw is not None else json.dumps(self.o).encode())
        result=call("run",p)
        self.assertEqual(result.returncode,2,result.stderr)
        self.assertEqual(result.stdout,b"")
        r=json.loads(result.stderr)
        self.assertEqual(r,{"status":"REFUSED","reason":reason,"real_orders":0})
    def test_alpha_and_beta_installed_entry(self):
        for f,expected,branch in [("alpha.json",(3,13,-3,9),"A"),("beta.json",(2,4,-8,12),"B")]:
            with self.subTest(file=f):
                p=ROOT/"fixtures"/f
                v=call("validate",p);plan=call("plan",p);a=call("run",p);b=call("run",p)
                self.assertEqual([v.returncode,plan.returncode,a.returncode,b.returncode],[0]*4)
                self.assertEqual(a.stdout,b.stdout)
                d=json.loads(a.stdout)
                self.assertEqual(d['result'],dict(zip(('fixture_count','fixture_sum','fixture_min','fixture_max'),expected)))
                self.assertEqual(d['branch'],branch);self.assertEqual(d['real_orders'],0)
                self.assertEqual(d['qualification'],'NOT_EVALUATED')
                self.assertEqual(json.loads(v.stdout)['spec_sha256'],d['spec_sha256'])
                self.assertEqual(json.loads(plan.stdout)['source_sha256'],d['source_sha256'])
                self.assertNotIn('result',json.loads(plan.stdout))
    def test_scope(self): self.check_refusal('SCOPE_NOT_ENABLED',lambda x:x.update(scope='historical'))
    def test_adapter(self): self.check_refusal('ADAPTER_NOT_ENABLED',lambda x:x.update(adapter='native'))
    def test_c_disabled(self): self.check_refusal('BRANCH_NOT_ENABLED',lambda x:x.update(branch='C'))
    def test_unknown_field(self): self.check_refusal('RUNSPEC_FIELDS',lambda x:x.update(extra=True))
    def test_duplicate_key(self): self.check_refusal('DUPLICATE_KEY',raw=b'{"scope":"synthetic_fixture","scope":"x"}')
    def test_nonfinite(self): self.check_refusal('NONFINITE_JSON',raw=b'{"x":NaN}')
    def test_large_int(self): self.check_refusal('INVALID_JSON',raw=b'{"x":'+b'9'*5000+b'}')
    def test_size(self): self.check_refusal('CONFIG_TOO_LARGE',raw=b' '*131073)
    def test_market_scope(self): self.check_refusal('MARKET_NOT_ENABLED',lambda x:x['market'].update(id='OTHER'))
    def test_timeframe(self): self.check_refusal('INVALID_TIMEFRAME',lambda x:x['market'].update(timeframe_seconds=59))
    def test_future(self): self.check_refusal('OBSERVATION_NOT_AVAILABLE',lambda x:x['rows'][0].update(available_time='2000-01-01T00:10:01Z'))
    def test_wrong_availability(self): self.check_refusal('AVAILABILITY_BEFORE_EVENT',lambda x:x['rows'][0].update(available_time='1999-12-31T23:59:59Z'))
    def test_nonmonotone(self): self.check_refusal('NONMONOTONIC_OR_SUBTIMEFRAME',lambda x:x['rows'][1].update(event_time='2000-01-01T00:00:59Z'))
    def test_hash(self): self.check_refusal('SOURCE_HASH_MISMATCH',lambda x:x['rows'][0].update(value=33))
    def test_window(self): self.check_refusal('EVENT_OUTSIDE_WINDOW',lambda x:x['window'].update(start='2000-01-01T00:01:00Z'))
    def test_later_effective(self): self.check_refusal('INVALID_WINDOW_OR_EFFECTIVE_TIME',lambda x:x['source'].update(effective_at='2000-01-01T00:01:00Z'))
    def test_bools(self): self.check_refusal('INVALID_FIXTURE_VALUE',lambda x:x['rows'][0].update(value=True))
    def test_budget(self): self.check_refusal('INVALID_ROW_COUNT',lambda x:x['budget'].update(max_rows=2))
    def test_worker(self): self.check_refusal('INVALID_WORKER_BUDGET',lambda x:x['budget'].update(max_workers=2))
    def test_capital(self): self.check_refusal('ACCOUNTING_NOT_ENABLED',lambda x:x['accounting'].update(capital_minor_units=1))
    def test_strategy(self): self.check_refusal('STRATEGY_NOT_ENABLED',lambda x:x['strategy'].update(id='different'))
    def test_source_classification(self): self.check_refusal('SOURCE_NOT_ENABLED',lambda x:x['source'].update(classification='REAL'))
    def test_timezone(self): self.check_refusal('INVALID_DECISION_TIME',lambda x:x.update(decision_at='2000-01-01T00:10:00+00:00'))
    def test_inaccessible(self):
        a=call('run',Path(self.temp.name)/'missing.json')
        self.assertEqual(a.returncode,2);self.assertEqual(a.stdout,b'')
        self.assertEqual(json.loads(a.stderr)['reason'],'CONFIG_UNREADABLE')

if __name__=='__main__': unittest.main()
