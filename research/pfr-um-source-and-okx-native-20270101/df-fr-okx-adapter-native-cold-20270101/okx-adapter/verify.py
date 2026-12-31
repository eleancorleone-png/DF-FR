"""Exercise fixture intake through the PFR bridge, writer, and SQLite readback."""

import argparse
import copy
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
from unittest import TestCase, TextTestRunner, defaultTestLoader, mock

HERE = Path(__file__).resolve().parent
# CPython's Windows embedded distribution omits the script dir from sys.path.
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import journal_candidate as journal
import okx_source as source

FIXTURE = json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))
FAMILIES = tuple(FIXTURE["option_families"])
SPOT, LINEAR, INVERSE = "SYNA-QX", "SYNA-QX-SWAP", "SYNA-USD-SWAP"
NOW = int(FIXTURE["time_response"]["data"][0]["ts"])
T = int(FIXTURE["candle_push"]["data"][0][0])
BAR = source.BAR_MS
NS = source.NS_PER_MS
COMMITTED = "COMMITTED_SHARED_OBSERVATION_AND_CONSUMER"
RECEIPTS = []


def block_network(event, _args):
    if event.startswith("socket."):
        raise RuntimeError("NETWORK_FORBIDDEN_IN_SYNTHETIC_REPLAY")


def batch():
    return {(scope["instType"], scope["instFamily"]): copy.deepcopy(scope["response"])
            for scope in FIXTURE["catalog"]}


def serialized_batch(responses=None):
    return {key: source.compact(value) for key, value in
            (batch() if responses is None else responses).items()}


def catalog(responses=None):
    return source.catalog(serialized_batch(responses), FAMILIES)


def clock():
    anchor = time.monotonic_ns()
    wall = lambda: NOW * NS + time.monotonic_ns() - anchor
    response = source.compact(FIXTURE["time_response"])
    return source.ClockBracket.from_rest(response, anchor - 10 * NS, (NOW - 10) * NS,
                                         anchor, NOW * NS), wall


def frame(symbol=SPOT, label=T, confirm="1", close=None):
    push = copy.deepcopy(FIXTURE["candle_push"])
    push["arg"]["instId"] = symbol
    push["data"][0][0] = str(label)
    push["data"][0][-1] = confirm
    if close is not None:
        push["data"][0][4] = close
    return json.dumps(push, indent=2)  # Exact whitespace must survive storage.


def acknowledge(epoch, symbol, connection="fixtureConn"):
    message = {"id": epoch.command["id"], "event": "subscribe", "connId": connection,
               "arg": {"channel": source.CHANNEL, "instId": symbol}}
    return epoch.receive(source.compact(message))


def sql(run, symbol, query):
    path = run.paths[symbol]
    with journal.opened(path, "ro", source=next(p.source for p in run.cohort if p.symbol == symbol)) as db:
        return db.execute(query).fetchall()


def lock_probe(root, path, binding):
    journal.R = root
    now, wall = time.monotonic_ns(), time.time_ns()
    try:
        with journal.Writer(path, now, wall, wall, source=binding, validator_fn=lambda *_: None):
            raise AssertionError("A second writer acquired a held lane")
    except journal.JournalError as error:
        if str(error) != "WRITER_BUSY":
            raise
        print("WRITER_BUSY")


class Verify(TestCase):
    def setUp(self):
        self.products = catalog()
        self.bracket, self.wall = clock()
        self.events = []

    def tearDown(self):
        RECEIPTS.append({"test": self._testMethodName, "observations": self.events})

    def run_for(self, selected=(SPOT, LINEAR)):
        cohort, _ = source.subscription(self.products, selected, NOW, "fixturePlan")
        return source.FixtureRun(journal.R / self._testMethodName, cohort)

    def status(self, result, expected):
        self.events.append(result)
        self.assertEqual(result["status"], expected)

    def counts(self, run, symbol):
        out = journal.status(run.paths[symbol], source=self.products[symbol].source)
        self.events.append({"instrument": symbol, "journal_readback": out})
        return out

    def test_batch_catalog_identity_and_one_shared_subscription(self):
        selected = tuple(p.symbol for p in self.products.values() if p.eligible)
        cohort, request = source.subscription(self.products, selected, NOW, "fixturePlan")
        self.assertEqual({p.product for p in cohort},
                         {"SPOT", "LINEAR_SWAP", "INVERSE_SWAP", "LINEAR_FUTURES", "INVERSE_FUTURES", "OPTION"})
        self.assertEqual(len({p.source for p in cohort}), 6)
        self.assertEqual(len(request["args"]), 6)
        self.assertEqual(self.products[INVERSE].settlement, "SYNA")
        self.assertEqual(self.products[LINEAR].contract_value_ccy, "SYNA")
        with self.assertRaisesRegex(source.SourceError, "PLAN_INELIGIBLE"):
            source.subscription(self.products, ("SYNB-QX",), NOW, "fixturePlan")
        bad = batch()
        del bad["OPTION", "SYNA-USD"]
        with self.assertRaisesRegex(source.SourceError, "INCOMPLETE_CATALOG"):
            catalog(bad)
        bad = batch()
        bad["SWAP", ""]["data"][0]["instId"] = SPOT
        with self.assertRaisesRegex(source.SourceError, "AMBIGUOUS_INSTRUMENT_ID"):
            catalog(bad)
        bad = batch()
        bad["OPTION", "SYNA-USD"]["data"][0]["instFamily"] = "SYNA-QX"
        with self.assertRaisesRegex(source.SourceError, "CONTRACT_METADATA"):
            catalog(bad)
        self.events.append({"request": request, "products": {p.symbol: p.product for p in cohort}})

    def test_shared_all_products_and_exact_timestamp_witness(self):
        selected = tuple(p.symbol for p in self.products.values() if p.eligible)
        run = self.run_for(selected)
        with run.epoch(self.products, self.bracket, "fixtureA", self.wall) as epoch:
            for product in run.cohort:
                self.status(acknowledge(epoch, product.symbol), "SUBSCRIPTION_ACK")
            self.status(epoch.receive(frame(confirm="0")), "UNCLOSED_NOT_STORED")
            for product in run.cohort:
                self.status(epoch.receive(frame(product.symbol)), COMMITTED)
            self.status(epoch.receive(frame(close="4.000")), "REPLAY_NO_RECOMPUTE")
            self.status(epoch.receive(frame(SPOT, T + BAR)), COMMITTED)

        for product in run.cohort:
            sym = product.symbol
            rows = sql(run, sym, "SELECT envelope,receipt,received_mono,witness_mono FROM observations ORDER BY seq")
            self.assertEqual(len(rows), 2 if sym == SPOT else 1)
            for i, (envelope, receipt, received, witness) in enumerate(rows):
                envelope = json.loads(envelope)
                self.assertEqual(envelope["okx_wire_text"], frame(sym, T + i * BAR))
                self.assertEqual(envelope["exchange_event_ms"], None)
                self.assertEqual(envelope["event_ms_kind"], "BAR_END_EXCLUSIVE")
                self.assertEqual(envelope["event_ms"], T + (i + 1) * BAR)
                self.assertLessEqual(envelope["event_ms"], envelope["exchange_clock_bounds_ms"][0])
                self.assertEqual(envelope["volume_units"], list(product.volume_units))
                self.assertEqual(envelope["source"], product.source)
                self.assertEqual(envelope["received_mono_ns"], received)
                self.assertGreater(witness, received)
                if i > 0:
                    self.assertGreater(received, rows[i - 1][3])
                self.events.append({"instrument": sym, "stored_envelope": envelope,
                                    "consumer_receipt": json.loads(receipt), "witness_mono": witness})
            status = self.counts(run, sym)
            self.assertEqual(status["active_sessions"], 0)
            self.assertEqual(status["persisted_commit_witnesses"], len(rows))
            self.assertTrue(status["sqlite_integrity_pass"])

    def test_gap_reconnect_no_splice_and_two_attempt_bound(self):
        run = self.run_for((SPOT,))
        with run.epoch(self.products, self.bracket, "fixtureA", self.wall) as epoch:
            self.status(acknowledge(epoch, SPOT), "SUBSCRIPTION_ACK")
            self.status(epoch.receive(frame()), COMMITTED)
            self.status(epoch.receive(frame(label=T + 2 * BAR)), COMMITTED)
            notice = {"event": "notice", "code": "64008", "connId": "fixtureConn", "msg": "synthetic"}
            self.status(epoch.receive(source.compact(notice)), "NOTICE_RECONNECT_REQUIRED")
            self.status(epoch.receive(frame(label=T + 3 * BAR)), "EPOCH_TERMINAL")
        with self.assertRaisesRegex(source.SourceError, "RECONNECT_NOT_ADMITTED"):
            with run.epoch(self.products, self.bracket, "fixtureB", self.wall):
                self.fail("stale bracket opened a writer")
        time.sleep(0.025)  # The next bracket's send is after the prior terminal cut.
        bracket, wall = clock()
        with self.assertRaisesRegex(source.SourceError, "RECONNECT_BACKOFF"):
            with run.epoch(self.products, bracket, "fixtureB", wall):
                self.fail("early reconnect opened a writer")
        time.sleep(1.05)
        bracket, wall = clock()
        with run.epoch(self.products, bracket, "fixtureB", wall) as epoch:
            self.status(acknowledge(epoch, SPOT, "fixtureConnB"), "SUBSCRIPTION_ACK")
            self.status(epoch.receive(frame(label=T + 2 * BAR)), "REPLAY_NO_RECOMPUTE")
            self.status(epoch.receive(frame(label=T + 3 * BAR)), COMMITTED)
            self.status(epoch.transport_ended(), "FIXTURE_TRANSPORT_ENDED")
        with self.assertRaisesRegex(source.SourceError, "EPOCH_ATTEMPT_BUDGET"):
            with run.epoch(self.products, bracket, "fixtureC", wall):
                self.fail("third attempt opened a writer")
        rows = sql(run, SPOT, "SELECT generation,segment,record_index,open_ms FROM observations ORDER BY seq")
        self.assertEqual(rows, [(1, 1, 1, T), (1, 2, 1, T + 2 * BAR), (2, 3, 1, T + 3 * BAR)])
        stats = self.counts(run, SPOT)
        self.assertEqual((stats["gap_segments"], stats["sessions"], stats["interrupted_segments"]), (1, 2, 2))
        self.events.append({"observation_generation_segment_index_open": rows})

    def test_lifecycle_fences_one_tool_without_readmission(self):
        run = self.run_for()
        with run.epoch(self.products, self.bracket, "fixtureA", self.wall) as epoch:
            for symbol in (SPOT, LINEAR):
                self.status(acknowledge(epoch, symbol), "SUBSCRIPTION_ACK")
            self.status(epoch.receive(frame()), COMMITTED)
            changed = batch()
            changed["SPOT", ""]["data"][0]["state"] = "suspend"
            refresh = epoch.refresh_catalog(serialized_batch(changed), FAMILIES)
            self.assertEqual(refresh["lanes_fenced"], 1)
            self.events.append(refresh)
            self.assertEqual(sql(run, SPOT, "SELECT state FROM sessions"), [("HOLD",)])
            self.assertEqual(sql(run, LINEAR, "SELECT state FROM sessions"), [("ACTIVE",)])
            self.status(epoch.receive(frame(label=T + BAR)), "SKIP_LIFECYCLE_FENCED")
            self.status(epoch.receive(frame(LINEAR)), COMMITTED)
            self.assertEqual(epoch.refresh_catalog(serialized_batch(), FAMILIES)["lanes_fenced"], 1)
        self.assertEqual(self.counts(run, SPOT)["closed_unique_records"], 1)
        self.assertEqual(self.counts(run, LINEAR)["closed_unique_records"], 1)

    def test_expiry_and_scheduled_changes_bound_plan(self):
        future = "SYNA-QX-270326"
        expiry = self.products[future].expiry_ms
        with self.assertRaisesRegex(source.SourceError, "PLAN_LIFECYCLE"):
            source.subscription(self.products, (future,), expiry, "fixturePlan")
        changed = batch()
        changed["SPOT", ""]["data"][0]["upcChg"] = [
            {"param": "tickSz", "newValue": "0.10", "effTime": str(NOW)}]
        with self.assertRaisesRegex(source.SourceError, "PLAN_LIFECYCLE"):
            source.subscription(catalog(changed), (SPOT,), NOW, "fixturePlan")
        with self.assertRaisesRegex(source.SourceError, "PLAN_LIFECYCLE"):
            source.subscription(self.products, (SPOT,), T - 2 * BAR, "fixturePlan")
        expired = copy.deepcopy(batch())
        expired["FUTURES", ""]["data"][0]["expTime"] = str(NOW - 1)
        with self.assertRaisesRegex(source.SourceError, "PLAN_LIFECYCLE"):
            source.subscription(catalog(expired), (future,), NOW, "fixturePlan")
        self.events.append({"expiry": expiry, "scheduled_change_ms": NOW, "continuous_start_ms": T - BAR})

    def test_scheduled_fence_is_persisted_without_a_market_frame(self):
        revised = batch()
        revised["SPOT", ""]["data"][0]["expTime"] = str(NOW + 1_000)
        self.products = catalog(revised)
        run = self.run_for((SPOT, LINEAR))
        wall_time = lambda: self.bracket.received_wall + (
            source.time.monotonic_ns() - self.bracket.received_mono)
        with run.epoch(self.products, self.bracket, "fixtureA", wall_time) as epoch:
            for symbol in (SPOT, LINEAR):
                self.status(acknowledge(epoch, symbol), "SUBSCRIPTION_ACK")
            mono_now = epoch.last_frame + 1_100 * NS
            with mock.patch.object(source, "time", mock.Mock(wraps=time)) as sample_clock:
                sample_clock.monotonic_ns.return_value = mono_now
                self.status(epoch.poll(), "WAIT")
            rows = sql(run, SPOT, "SELECT state FROM sessions")
            self.assertEqual(rows, [("HOLD",)])
            self.assertEqual(sql(run, LINEAR, "SELECT state FROM sessions"), [("ACTIVE",)])
            self.events.append({"instrument": SPOT, "session_states": rows})

    def test_confirmed_future_row_fences_only_its_lane(self):
        run = self.run_for()
        with run.epoch(self.products, self.bracket, "fixtureA", self.wall) as epoch:
            for symbol in (SPOT, LINEAR):
                self.status(acknowledge(epoch, symbol), "SUBSCRIPTION_ACK")
            self.status(epoch.receive(frame(label=T + 6 * BAR)), "HOLD_SOURCE_CONTRACT")
            self.status(epoch.receive(frame()), "SKIP_BLOCKED_SYMBOL")
            self.status(epoch.receive(frame(LINEAR)), COMMITTED)
        self.assertEqual(self.counts(run, SPOT)["closed_unique_records"], 0)

    def test_conflicting_final_row_fences_lane(self):
        run = self.run_for((SPOT,))
        with run.epoch(self.products, self.bracket, "fixtureA", self.wall) as epoch:
            self.status(acknowledge(epoch, SPOT), "SUBSCRIPTION_ACK")
            self.status(epoch.receive(frame()), COMMITTED)
            self.status(epoch.receive(frame(close="3.1")), "HOLD_SOURCE_LABEL_CONFLICT")
        self.assertEqual(self.counts(run, SPOT)["closed_unique_records"], 1)

    def test_pre_ack_push_stops_epoch(self):
        run = self.run_for((SPOT,))
        with run.epoch(self.products, self.bracket, "fixtureA", self.wall) as epoch:
            self.status(epoch.receive(frame()), "UNACKNOWLEDGED_OR_WRONG_EPOCH")
            self.status(acknowledge(epoch, SPOT), "EPOCH_TERMINAL")
        self.assertEqual(self.counts(run, SPOT)["closed_unique_records"], 0)

    def test_fixture_text_heartbeat_and_pong_timeout(self):
        run = self.run_for((SPOT,))
        wall_time = lambda: self.bracket.received_wall + (
            source.time.monotonic_ns() - self.bracket.received_mono)
        with run.epoch(self.products, self.bracket, "fixtureA", wall_time) as epoch:
            self.status(acknowledge(epoch, SPOT), "SUBSCRIPTION_ACK")
            clock_mock = mock.Mock(wraps=time)
            with mock.patch.object(source, "time", clock_mock):
                clock_mock.monotonic_ns.return_value = epoch.last_frame + source.IDLE_NS - 1
                self.status(epoch.poll(), "WAIT")
                clock_mock.monotonic_ns.return_value += 1
                self.status(epoch.poll(), "PING_DUE")
                clock_mock.monotonic_ns.return_value += NS
                self.status(epoch.receive("pong"), "PONG_CONTROL_ONLY")
                clock_mock.monotonic_ns.return_value += source.IDLE_NS
                self.status(epoch.poll(), "PING_DUE")
                clock_mock.monotonic_ns.return_value += source.PONG_DEADLINE_NS
                self.status(epoch.poll(), "PONG_TIMEOUT")
        self.assertEqual(self.counts(run, SPOT)["closed_unique_records"], 0)

    def test_rate_limit_is_terminal_without_retry(self):
        run = self.run_for((SPOT,))
        with run.epoch(self.products, self.bracket, "fixtureA", self.wall) as epoch:
            self.status(epoch.receive('{"event":"error","code":"50011"}'), "WS_RATE_LIMIT")
        bracket, wall = clock()
        with self.assertRaisesRegex(source.SourceError, "RECONNECT_NOT_ADMITTED"):
            with run.epoch(self.products, bracket, "fixtureB", wall):
                self.fail("rate-limited epoch reopened")
        with self.assertRaisesRegex(source.SourceError, "REST_RATE_LIMIT"):
            source.history('{"code":"50011","msg":"synthetic throttle","data":[]}',
                           self.products[SPOT], NOW)

    def test_invalid_batch_and_decimal_shapes(self):
        run = self.run_for()
        with run.epoch(self.products, self.bracket, "fixtureA", self.wall) as epoch:
            for symbol in (SPOT, LINEAR):
                self.status(acknowledge(epoch, symbol), "SUBSCRIPTION_ACK")
            message = json.loads(frame())
            message["data"].append(message["data"][0])
            self.status(epoch.receive(source.compact(message)), "HOLD_SOURCE_CONTRACT")
            message = json.loads(frame(LINEAR))
            message["data"][0][-1] = 1
            self.status(epoch.receive(source.compact(message)), "HOLD_SOURCE_CONTRACT")
        for raw in ("NaN", "-1", "1e3", "١"):
            with self.assertRaisesRegex(source.SourceError, "INVALID_DECIMAL"):
                source.number(raw)
        with self.assertRaisesRegex(source.SourceError, "DUPLICATE_JSON_KEY"):
            source.parse('{"arg":0,"arg":1}')

    def test_history_sorts_closed_rows_without_inventing_exact_availability(self):
        data = [json.loads(frame(label=T + 4 * BAR))["data"][0],
                json.loads(frame(label=T + 6 * BAR, confirm="0"))["data"][0],
                json.loads(frame())["data"][0]]
        response = {"code": "0", "msg": "", "data": data}
        rows = source.history(source.compact(response), self.products[SPOT], NOW)
        self.assertEqual([r[0] for r in rows], [str(T), str(T + 4 * BAR)])
        with self.assertRaisesRegex(source.SourceError, "HISTORY_CLOSED_TIME"):
            source.history(source.compact(response), self.products[SPOT], T)
        self.events.append({"history_rows": rows, "journal_rows_written": 0})

    def test_clock_drift_and_rtt(self):
        bracket = self.bracket
        lower, upper = bracket.bounds_ms(bracket.received_mono, bracket.received_wall)
        self.assertLess(lower, NOW)
        self.assertGreater(upper, NOW)
        with self.assertRaisesRegex(source.SourceError, "CLOCK_STALE_OR_FUTURE"):
            bracket.bounds_ms(bracket.received_mono + 120_001 * NS, bracket.received_wall + 120_001 * NS)
        with self.assertRaisesRegex(source.SourceError, "CLOCK_WALL_STEP"):
            bracket.bounds_ms(bracket.received_mono + NS, bracket.received_wall + 20 * NS)
        with self.assertRaisesRegex(source.SourceError, "CLOCK_RTT"):
            source.ClockBracket.from_rest(source.compact(FIXTURE["time_response"]),
                bracket.received_mono - 251 * NS, bracket.received_wall - 251 * NS,
                bracket.received_mono, bracket.received_wall)
        self.events.append({"projection_at_sample_ms": [lower, upper]})

    def test_cross_process_writer_exclusivity_and_db_identity(self):
        run = self.run_for((SPOT,))
        with run.epoch(self.products, self.bracket, "fixtureA", self.wall):
            path = run.paths[SPOT]
            child = subprocess.run([sys.executable, "-B", str(HERE / "verify.py"), "--lock-probe",
                                    str(journal.R), str(path), self.products[SPOT].source],
                                   capture_output=True, text=True, timeout=10)
            self.events.append({"returncode": child.returncode, "stdout": child.stdout, "stderr": child.stderr})
            self.assertEqual((child.returncode, child.stdout.strip()), (0, "WRITER_BUSY"))
            with self.assertRaisesRegex(journal.JournalError, "DB_META"):
                journal.status(path, source=self.products[LINEAR].source)

    def test_commit_without_witness_never_returns_usable_receipt(self):
        run = self.run_for((SPOT,))
        original = journal.Writer.observe

        def inject(writer, wire, rx_wall, rx_mono, advance):
            def fail(point):
                if point == "after_commit":
                    raise RuntimeError("synthetic failure after commit")
            return original(writer, wire, rx_wall, rx_mono, advance, hook=fail)

        with run.epoch(self.products, self.bracket, "fixtureA", self.wall) as epoch:
            self.status(acknowledge(epoch, SPOT), "SUBSCRIPTION_ACK")
            with mock.patch.object(journal.Writer, "observe", inject):
                self.status(epoch.receive(frame()), "SHARD_HOLD_WRITER_OR_WITNESS_UNKNOWN")
            self.status(epoch.receive(frame(label=T + BAR)), "EPOCH_TERMINAL")
        status = self.counts(run, SPOT)
        self.assertEqual((status["closed_unique_records"], status["persisted_commit_witnesses"]), (1, 0))
        bracket, wall = clock()
        with self.assertRaisesRegex(source.SourceError, "RECONNECT_NOT_ADMITTED"):
            with run.epoch(self.products, bracket, "fixtureB", wall):
                self.fail("uncertain result reopened a lane")


def main():
    sys.addaudithook(block_network)
    if len(sys.argv) == 5 and sys.argv[1] == "--lock-probe":
        lock_probe(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4])
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    work = args.work_dir.resolve(strict=True)
    journal.R = Path(tempfile.mkdtemp(prefix="okx-synthetic-", dir=work))
    result = TextTestRunner(verbosity=2).run(defaultTestLoader.loadTestsFromTestCase(Verify))
    report = {"classification": FIXTURE["classification"], "python": sys.version.split()[0],
              "sqlite": sqlite3.sqlite_version, "platform": sys.platform,
              "SQLite_fixture_root": str(journal.R), "tests_run": result.testsRun,
              "tests_failed": len(result.failures), "tests_errored": len(result.errors),
              "exchange_requests": 0, "real_orders": 0, "receipts": RECEIPTS}
    if args.receipt:
        with args.receipt.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(report, out, indent=2, sort_keys=True)
            out.write("\n")
    print(json.dumps({k: v for k, v in report.items() if k != "receipts"}, sort_keys=True))
    return int(not result.wasSuccessful())


if __name__ == "__main__":
    raise SystemExit(main())
