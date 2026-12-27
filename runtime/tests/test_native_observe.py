"""Optional native process tests: only new synthetic catalog bar fixtures."""
import json,os,subprocess,tempfile,unittest
from pathlib import Path
from test_catalog import source,enc,dig
CLI=os.environ['DF_FR_TEST_CLI']
EPOCH=946684800000

def invoke(*args):return subprocess.run([CLI,*map(str,args)],capture_output=True,timeout=20)

class Native(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.db=Path(self.tmp.name)/'catalog.sqlite';self.ok('task-init',self.db);self.ok('catalog-init',self.db)
    def ok(self,*a):
        r=invoke(*a);self.assertEqual(r.returncode,0,(r.stdout,r.stderr));return json.loads(r.stdout)
    def denied(self,reason,*a):
        r=invoke(*a);self.assertEqual(r.returncode,2,(r.stdout,r.stderr));self.assertEqual(r.stdout,b'');self.assertEqual(json.loads(r.stderr)['reason'],reason)
    def add(self,o):
        p=Path(self.tmp.name)/'source.json';p.write_bytes(enc(o));return self.ok('catalog-ingest',self.db,p)['series']
    def test_two_source_native_callbacks_and_repeat(self):
        s=self.add(source('a',offset=EPOCH));self.add(source('b','us',offset=EPOCH))
        t=(EPOCH+123000)*1000;r=self.ok('native-observe',self.db,s,t);q=self.ok('native-observe',self.db,s,t)
        self.assertEqual(r,q);self.assertEqual(r['engine'],'2.0.0rc11');self.assertEqual(r['callback_count'],2);self.assertEqual(r['orders'],0);self.assertEqual(r['fills'],0);self.assertEqual(r['positions'],0);self.assertEqual(r['real_orders'],0);self.assertEqual(r['qualification'],'NOT_EVALUATED');self.assertEqual(len(r['available_source_refs'][0]),2)
        self.assertEqual(r['callbacks'][0][1:4],[(EPOCH+60000)*1000000,(EPOCH+62000)*1000000,(EPOCH+62000)*1000000]);self.assertEqual(r['callbacks'][0][4:],['10','12','9','11','4.25'])
    def test_different_series_five_minutes(self):
        o=source('five',instrument='SYNTHETIC.Y',venue='SYNTHETIC.W',offset=EPOCH);o['series']['interval_seconds']=300
        for i,row in enumerate(o['rows']):row.update(open=EPOCH+i*300000,close_inclusive=EPOCH+(i+1)*300000-1,available_at=EPOCH+(i+1)*300000+1000)
        o['rows_sha256']=dig(o['rows']);s=self.add(o);r=self.ok('native-observe',self.db,s,(EPOCH+602000)*1000);self.assertEqual(r['callback_count'],2);self.assertIn('-5-MINUTE-',r['callbacks'][0][0]);self.assertEqual(r['series'],s)
    def test_unknown_availability_blocks_native(self):
        s=self.add(source('unknown',offset=EPOCH,available=False));self.denied('NO_AVAILABLE_BARS_OR_LIMIT','native-observe',self.db,s,(EPOCH+999000)*1000)
    def test_future_availability_blocks_native(self):
        s=self.add(source('future',offset=EPOCH));self.denied('NO_AVAILABLE_BARS_OR_LIMIT','native-observe',self.db,s,(EPOCH+61000)*1000);r=self.ok('native-observe',self.db,s,(EPOCH+63000)*1000);self.assertEqual(r['callback_count'],1)
    def test_precision_refuses_no_rounding(self):
        o=source('precision',offset=EPOCH);o['rows'][0]['ohlcv'][0]='10.001';o['rows_sha256']=dig(o['rows']);s=self.add(o);self.denied('NATIVE_PRECISION_MISMATCH','native-observe',self.db,s,(EPOCH+123000)*1000)
    def test_late_out_of_order_refused(self):
        o=source('late',offset=EPOCH);o['rows'][0]['available_at']=EPOCH+150000;o['rows_sha256']=dig(o['rows']);s=self.add(o);self.denied('NATIVE_ARRIVAL_ORDER_UNSUPPORTED','native-observe',self.db,s,(EPOCH+160000)*1000)

if __name__=='__main__':unittest.main()
