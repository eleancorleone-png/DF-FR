"""Metadata-only validation of the fixed capture index CLI; does not replay book state."""
import collections
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import capture_index as ci
BASE=Path(__file__).resolve().parent
ARCHIVE=Path(os.environ["DF_FR_TEST_CAPTURE_ARCHIVE"]) if "DF_FR_TEST_CAPTURE_ARCHIVE" in os.environ else None
INDEX=Path(os.environ["DF_FR_TEST_CAPTURE_INDEX"]) if "DF_FR_TEST_CAPTURE_INDEX" in os.environ else None
CMD=[sys.executable,"-B",str(BASE/"capture_index.py")]

def sha(path):
    with open(path,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def cli(*args,ok=True):
    r=subprocess.run(CMD+list(map(str,args)),capture_output=True,text=True)
    if ok:
        if r.returncode:raise AssertionError("CLI failed")
        return json.loads(r.stdout)
    if not r.returncode:raise AssertionError("CLI unexpectedly passed")
    assert not r.stdout, "failure must not emit financial-data output"
    assert "CAPTURE_INDEX_REJECTED" in r.stderr or "required: pin" in r.stderr, "fixed CLI rejection expected"
    return r

def envelope(ordinal=0,receive=100,raw=None):
    if raw is None:
        raw={"channel":"book","type":"update","data":[
            {"symbol":"PF_XBTUSD","timestamp":"2026-12-26T23:19:45.123456701Z","bids":[]},
            {"symbol":"PF_ETHUSD","timestamp":"2026-12-26T23:19:45.123456702Z","asks":[]}]}
    return json.dumps({"ordinal":ordinal,"receive_ns":receive,"raw":json.dumps(raw)})

class Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if ARCHIVE is None or INDEX is None:
            raise unittest.SkipTest("explicit DF_FR_TEST_CAPTURE_ARCHIVE and DF_FR_TEST_CAPTURE_INDEX not supplied")
        cls.source_hash=sha(ARCHIVE); cls.index_hash=sha(INDEX)
        cls.con=ci.open_readonly(INDEX)
        cls.bounds=cls.con.execute("select min(receive_ns),max(receive_ns) from message").fetchone()
    @classmethod
    def tearDownClass(cls):
        cls.con.close()
        assert sha(ARCHIVE)==cls.source_hash==ci.ARCHIVE_PIN
        assert sha(INDEX)==cls.index_hash

    def test_01_pins(self):
        self.assertEqual(sha(ARCHIVE), ci.ARCHIVE_PIN)
        with zipfile.ZipFile(ARCHIVE) as z, z.open(ci.MEMBER) as f:
            self.assertEqual(hashlib.file_digest(f,"sha256").hexdigest(),ci.MEMBER_PIN)
    def test_02_schema_integrity(self):
        self.assertEqual(self.con.execute("pragma integrity_check").fetchone(),("ok",))
        self.assertEqual([r[1] for r in self.con.execute("pragma table_info(message)")],
                         ["ordinal","receive_ns","message_type","raw_sha256"])
        self.assertEqual([r[1] for r in self.con.execute("pragma table_info(book_record)")],
                         ["ordinal","item","asset","record_type","venue_ns","venue_order"])
        self.assertEqual(self.con.execute("select count(*) from message").fetchone(),(25000,))
        self.assertEqual(self.con.execute("select count(*) from book_record").fetchone(),(24963,))
        self.assertEqual(self.con.execute("select count(*) from message where length(raw_sha256)<>64").fetchone(),(0,))
    def test_03_actual_independent_stream(self):
        hashes=hashlib.sha256(); n=0; ct=collections.Counter(); last_source={}; legacy={}; last_receive=None
        oracle=self.con.execute("select ordinal,receive_ns,message_type,raw_sha256 from message order by ordinal")
        book=self.con.execute("select ordinal,item,asset,record_type,venue_ns,venue_order from book_record order by ordinal,item")
        with zipfile.ZipFile(ARCHIVE) as z,z.open(ci.MEMBER) as f:
            for line in f:
                hashes.update(line); x=json.loads(line); raw=json.loads(x["raw"]); t=x["receive_ns"]
                kind="book_"+raw["type"] if raw.get("channel")=="book" else (
                    "heartbeat" if raw.get("channel")=="heartbeat" else "status_update" if raw.get("channel")=="status" else "subscribe_ack")
                self.assertEqual(next(oracle),(n,t,kind,hashlib.sha256(x["raw"].encode()).hexdigest()))
                ct["receive_backward"]+=int(last_receive is not None and t<last_receive)
                ct["receive_equal"]+=int(last_receive is not None and t==last_receive)
                last_receive=t; n+=1
                if raw.get("channel")!="book":continue
                for i,d in enumerate(raw["data"]):
                    a=d["symbol"]; stamp=d["timestamp"]
                    # Independent derivation: legacy datetime returns exact microseconds,
                    # recover the remaining digits by string position without floating point.
                    dt=datetime.fromisoformat(stamp)
                    delta=dt-ci.EPOCH
                    micro=(delta.days*86400+delta.seconds)*10**6+delta.microseconds
                    fraction=stamp.partition(".")[2].removesuffix("Z")
                    nanos=micro*1000+int((fraction+"000000000")[:9][6:])
                    prior=last_source.get(a)
                    order="first" if prior is None else ("equal" if nanos==prior else "forward" if nanos>prior else "backward")
                    self.assertEqual(next(book),(n-1,i,a,raw["type"],nanos,order))
                    ct[a+"_exact_equal"]+=int(order=="equal")
                    ct[a+"_legacy_equal"]+=int(legacy.get(a)==dt)
                    ct[a+"_backward"]+=int(order=="backward")
                    ct[a+"_records"]+=1
                    last_source[a]=nanos; legacy[a]=dt
        self.assertIsNone(next(oracle,None));self.assertIsNone(next(book,None))
        self.assertEqual(hashes.hexdigest(),ci.MEMBER_PIN)
        self.assertEqual(n,25000)
        expected={"PF_XBTUSD_exact_equal":494,"PF_ETHUSD_exact_equal":383,
                  "PF_XBTUSD_legacy_equal":687,"PF_ETHUSD_legacy_equal":491,
                  "PF_XBTUSD_records":16945,"PF_ETHUSD_records":8018,
                  "PF_XBTUSD_backward":0,"PF_ETHUSD_backward":0,"receive_backward":0,"receive_equal":0}
        self.assertEqual(dict(ct),expected)
    def test_04_asof_boundaries(self):
        lo,hi=self.bounds
        expected=[(lo-1,0,"BEFORE_CAPTURE"),(lo,1,"WITHIN_CAPTURE"),
                  (hi,25000,"WITHIN_CAPTURE"),(hi+1,25000,"AFTER_CAPTURE")]
        for t,n,coverage in expected:
            got=cli("asof",INDEX,t,self.index_hash)
            self.assertEqual((got["messages"],got["coverage"]),(n,coverage))
        self.assertEqual(cli("asof",INDEX,hi,self.index_hash)["book_records_by_asset"],
                         {"PF_XBTUSD":16945,"PF_ETHUSD":8018})
        self.assertEqual(cli("asof",INDEX,lo-1,self.index_hash)["book_records_by_asset"],
                         {"PF_XBTUSD":0,"PF_ETHUSD":0})
        cli("asof",INDEX,ci.FREEZE_NS,self.index_hash,ok=False)
        cli("asof",INDEX,hi,"0"*64,ok=False)
        cli("asof",INDEX,hi,ok=False)
    def test_05_no_overwrite_cli(self):
        cli("build",ARCHIVE,INDEX,ok=False)
        self.assertEqual(sha(INDEX),self.index_hash)
        cli("build",ARCHIVE,ARCHIVE,ok=False)
        self.assertEqual(sha(ARCHIVE),self.source_hash)
class SyntheticControls(unittest.TestCase):
    def test_06_missing_pin(self):
        with tempfile.TemporaryDirectory(dir=BASE) as td:
            p=Path(td)
            cli("build",p/"missing.zip",p/"out.sqlite",ok=False)
            bad=p/"bad.zip"; bad.write_bytes(b"synthetic invalid archive")
            cli("build",bad,p/"out.sqlite",ok=False)
            self.assertFalse((p/"out.sqlite").exists())
            with zipfile.ZipFile(bad,"w") as z:z.writestr("synthetic.txt","irrelevant")
            with patch.object(ci,"ARCHIVE_PIN",sha(bad)):
                with self.assertRaisesRegex(ValueError,"missing/duplicate"):ci.build(bad,p/"out.sqlite")
            self.assertFalse((p/"out.sqlite").exists())
            with zipfile.ZipFile(bad,"w") as z:z.writestr(ci.MEMBER,envelope()+"\n")
            with patch.object(ci,"ARCHIVE_PIN",sha(bad)):
                with self.assertRaisesRegex(ValueError,"member pin mismatch"):ci.build(bad,p/"out.sqlite")
            self.assertFalse((p/"out.sqlite").exists())
            self.assertFalse(list(p.glob(".metadata-index-*")))
    def test_07_multi_and_exact(self):
        i,t,k,h,rows=ci.parse_line(envelope(),0,None)
        self.assertEqual((i,t,k),(0,100,"book_update"))
        self.assertEqual([(x[0],x[1]) for x in rows],[(0,"PF_XBTUSD"),(1,"PF_ETHUSD")])
        self.assertEqual(rows[1][-1]-rows[0][-1],1)
        self.assertEqual(ci.exact_utc_ns("2026-12-27T01:00:00Z"),ci.FREEZE_NS)
        self.assertEqual(ci.parse_line(envelope(1,100),1,100)[0],1) # exact receive tie in message order
    def test_08_invalid_records(self):
        for blob,ordinal,previous in [(envelope(0,99),0,100),(envelope(2,100),0,None),
                                       (envelope(0,ci.FREEZE_NS),0,None), (envelope(0,True),0,None)]:
            with self.assertRaises(ValueError):ci.parse_line(blob,ordinal,previous)
        with self.assertRaises(ValueError):ci.exact_utc_ns("2026-12-26T23:19:45.1234567891Z")
        with self.assertRaises(ValueError):ci.exact_utc_ns("2026-12-26T23:19:45.123456789")
        with self.assertRaises(ValueError):ci.decode('{"x":1,"x":2}')
    def test_09_refuse_missing_index(self):
        with tempfile.TemporaryDirectory(dir=BASE) as td:
            cli("asof",Path(td)/"missing.sqlite",0,"0"*64,ok=False)

if __name__=="__main__":unittest.main(verbosity=2)
