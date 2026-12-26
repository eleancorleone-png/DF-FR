import unittest,sys,hashlib,json,pathlib,datetime as dt
from decimal import Decimal as D
from adapter import MarkObservation,MarkObservationSeries

def o(t,s="BTCUSDT",nextms=9999999999999,mark="100"):
    return MarkObservation(t,1,s,D(mark),D("100"),D("0.0001"),nextms)
class Controls(unittest.TestCase):
    def test_no_prior(self):self.assertEqual(MarkObservationSeries("BTCUSDT",[o(10)]).asof(10,20).status,"NO_PRIOR_OBSERVATION")
    def test_exact_tie_excluded(self):self.assertEqual(MarkObservationSeries("BTCUSDT",[o(10),o(20),o(20)]).asof(20,20).observation.received_ns,10)
    def test_equal_timestamp_stable(self):
        x=MarkObservationSeries("BTCUSDT",[o(10,mark="99"),o(10,mark="101")])
        self.assertEqual(x.asof(11,5).observation.mark,D("101"))
    def test_future_suffix_noninterference(self):
        a=MarkObservationSeries("BTCUSDT",[o(10),o(30)])
        b=MarkObservationSeries("BTCUSDT",[o(10),o(300)])
        self.assertEqual(a.asof(20,20),b.asof(20,20))
    def test_stale(self):self.assertEqual(MarkObservationSeries("BTCUSDT",[o(10)]).asof(20,9).status,"STALE_OBSERVATION")
    def test_fresh_boundary(self):self.assertEqual(MarkObservationSeries("BTCUSDT",[o(10)]).asof(20,10).status,"OBSERVED_PROJECTED_RATE_ONLY")
    def test_order(self):
        with self.assertRaisesRegex(ValueError,"RECEIVE_ORDER"):MarkObservationSeries("BTCUSDT",[o(20),o(10)])
    def test_symbol(self):
        with self.assertRaisesRegex(ValueError,"SYMBOL_OR_TYPE_MISMATCH"):MarkObservationSeries("BTCUSDT",[o(10,"ETHUSDT")])
    def test_cutoff_type(self):
        with self.assertRaisesRegex(ValueError,"INVALID_CUTOFF"):MarkObservationSeries("BTCUSDT",[o(10)]).asof(True,1)
    def test_invalid_observation(self):
        with self.assertRaisesRegex(ValueError,"INVALID_PRICE"):o(10,mark="0")
    def test_expired_horizon(self):
        x=MarkObservationSeries("BTCUSDT",[o(1_000_000,nextms=2)])
        self.assertEqual(x.asof(2_000_000,2_000_000).status,"FUNDING_HORIZON_EXPIRED")
    def test_forecast_never_settle(self):
        with self.assertRaisesRegex(ValueError,"PROJECTED_RATE_IS_NOT_SETTLED_FUNDING"):MarkObservationSeries("BTCUSDT",[o(10)]).settled_funding_input(o(10))

def actual(path,q8):
    import pyarrow.parquet as pq
    p=pathlib.Path(path);receipt=json.loads(pathlib.Path(q8).read_text())
    assert p.stat().st_size==98300
    with p.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==receipt["source_sha256"]=="10786dab45241a1cdf185b9edd390d8618d01c72ffb43d99141eed8c26f380bc"
    pf=pq.ParquetFile(p);assert pf.metadata.num_rows==3527
    rows=pf.read(columns=["received_time","event_time","symbol","mark_price","index_price","funding_rate","next_funding_time"]).to_pylist()
    obs=[MarkObservation(r["received_time"],r["event_time"],r["symbol"],D(r["mark_price"]),D(r["index_price"]),D(r["funding_rate"]),r["next_funding_time"]) for r in rows]
    series=MarkObservationSeries("BTCUSDT",obs)
    base=int(dt.datetime.fromisoformat("2026-09-02T12:00:00+00:00").timestamp())*10**9
    tested=diff=denied=0
    for t in [base+k*60*10**9 for k in range(1,60)]:
        decision=series.asof(t,5*10**9)
        expected=[a for a in obs if a.received_ns<t][-1]
        naive=[a for a in obs if a.event_ms*10**6<t][-1]
        assert decision.status=="OBSERVED_PROJECTED_RATE_ONLY" and decision.observation==expected
        assert decision.age_ns==t-expected.received_ns
        diff+=naive.received_ns>=t
        try:series.settled_funding_input(expected)
        except ValueError as e:assert str(e)=="PROJECTED_RATE_IS_NOT_SETTLED_FUNDING";denied+=1
        else:raise AssertionError("FORECAST_SETTLEMENT")
        tested+=1
    assert diff==receipt["exchange_event_only_future_receive"]==3 and tested==denied==59
    return {"status":"PASS_BOUNDED_SOURCE_ADAPTER","actual_rows":len(obs),"strict_observation_decisions":tested,"naive_lookahead_counterexamples":diff,"projected_funding_settlement_rejections":denied,"actual_settlement_input":"NOT_IMPLEMENTED","raw_exported":False}
if __name__=="__main__":
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Controls)
    run=unittest.TextTestRunner(stream=sys.stderr,verbosity=1).run(suite)
    assert run.wasSuccessful()
    result=actual(sys.argv[1],sys.argv[2])
    result["synthetic_controls"]=run.testsRun
    print(json.dumps(result,sort_keys=True))
