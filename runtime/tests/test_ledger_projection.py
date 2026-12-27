"""Read-only drilldown from verified synthetic virtual result; no deployed UI."""
import hashlib,json,os,sqlite3,subprocess,tempfile,unittest
from pathlib import Path
CLI=os.environ['DF_FR_TEST_CLI'];CORE=os.environ['DF_FR_CORE_CLI'];ROOT=Path(__file__).resolve().parent.parent

def invoke(cli,*a):return subprocess.run([cli,*map(str,a)],capture_output=True,timeout=25)

def ok(cli,*a):
    r=invoke(cli,*a)
    if r.returncode:raise AssertionError((r.stdout,r.stderr))
    return json.loads(r.stdout)

class Detail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.dir=Path(cls.tmp.name);cls.db=cls.dir/'runtime.sqlite'
        ok(CORE,'task-init',cls.db);ok(CORE,'worker-init',cls.db);cls.key=ok(CORE,'virtual-submit',cls.db,'W3-2','ledger','A')['task_key'];g=ok(CORE,'worker-claim',cls.db,cls.key,'fixture')['generation'];ok(CLI,'worker-run',cls.db,cls.key,'fixture',g)
        cls.pending=ok(CORE,'virtual-submit',cls.db,'W3-2','pending','B')['task_key'];cls.nonvirtual=ok(CORE,'task-submit',cls.db,ROOT/'fixtures/alpha.json')['task_key']
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def denied(self,reason,*a):
        r=invoke(CORE,*a);self.assertEqual(r.returncode,2,r.stderr);self.assertEqual(r.stdout,b'');self.assertEqual(json.loads(r.stderr)['reason'],reason)
    def view(self,*a):return ok(CORE,'virtual-ledger',self.db,self.key,*a)
    def test_exact_account_and_orders(self):
        v=self.view();self.assertEqual(v['scope'],'SYNTHETIC_VIRTUAL_CONTROL');self.assertEqual(v['qualification'],'NOT_EVALUATED');self.assertEqual(v['actual_market_fills'],'NOT_APPLICABLE');self.assertEqual(v['real_orders'],0);self.assertEqual(v['oracle_rows'],120);self.assertEqual(v['account']['virtual_cash_quote'],'99937.36150000');self.assertEqual(v['account']['fee_quote'],'61.972');self.assertEqual(v['order_counts']['submitted_orders'],10);self.assertEqual(v['order_counts']['fill_count'],8);self.assertEqual(v['order_counts']['partial_count'],2);self.assertEqual(v['order_counts']['zero_fill_cancels'],2);self.assertEqual(len(v['orders']),10);self.assertEqual(sum(len(x['fills']) for x in v['orders']),8)
    def test_pagination_and_immutable_receipt(self):
        a=self.view('--limit',3);out=a['orders'][:];cursor=a['next_offset']
        while cursor is not None:
            x=self.view('--limit',3,'--offset',cursor);self.assertEqual(x['receipt_sha256'],a['receipt_sha256']);out.extend(x['orders']);cursor=x['next_offset']
        self.assertEqual(out,self.view()['orders']);self.assertEqual(len({r['id'] for r in out}),10)
    def test_read_only_projection(self):
        h=hashlib.sha256(self.db.read_bytes()).hexdigest();self.view();v=ok(CORE,'runtime-status',self.db);m={r['key']:r for r in v['domains']['market']};self.assertEqual(m['virtual-control-receipts']['value'],1);self.assertEqual(m['virtual-ledger']['status'],'NOT_INTEGRATED');self.assertEqual(hashlib.sha256(self.db.read_bytes()).hexdigest(),h)
    def test_no_pending_nonvirtual_and_invalid_paging(self):
        self.denied('VIRTUAL_CONTROL_NOT_COMPLETED','virtual-ledger',self.db,self.pending);self.denied('NOT_VIRTUAL_CONTROL','virtual-ledger',self.db,self.nonvirtual);self.denied('INVALID_PAGE','virtual-ledger',self.db,self.key,'--limit',101)
    def test_corrupt_ledger_refuses_detail(self):
        dest=self.dir/'corrupt.sqlite';dest.write_bytes(self.db.read_bytes())
        with sqlite3.connect(dest) as d:d.execute('UPDATE receipts SET result_sha=? WHERE task_key=?',('0'*64,self.key))
        self.denied('RECEIPT_MISMATCH','virtual-ledger',dest,self.key)

if __name__=='__main__':unittest.main()
