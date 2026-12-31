"""Cold review. Executes public function extracts and synthetic SQLite only."""

import argparse
import ast
import copy
import hashlib
import importlib.util
import itertools
import json
import math
import random
import sqlite3
import statistics
import sys
import tempfile
import unittest
import zipfile
from contextlib import closing
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace


ARMS = ("adaptive", "fixed", "static", "random", "cash")
FEE = Decimal("0.005")
PACKAGE = "df_fr_shadow_evidence"
REVIEWED_ARCHIVE_SHA256 = "c2b6242e22c78eee91f62da5b99930d24602b98ce3a54af9c895b889476cee78"
SCHEMA = """CREATE TABLE commits(
 i INTEGER PRIMARY KEY, source_index INTEGER UNIQUE NOT NULL,
 source_receive INTEGER NOT NULL, source_witness INTEGER NOT NULL,
 source_seq INTEGER UNIQUE NOT NULL, state BLOB NOT NULL, receipt BLOB NOT NULL,
 witness INTEGER, witness_done INTEGER)"""


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(obj):
    return hashlib.sha256(encode(obj)).hexdigest()


def extract(text, names, env):
    body = [node for node in ast.parse(text).body
            if isinstance(node, ast.FunctionDef) and node.name in names]
    assert {node.name for node in body} == set(names)
    exec(compile(ast.Module(body=body, type_ignores=[]), "<public function extract>", "exec"), env)


def function_tree(text, name):
    return ast.dump(next(node for node in ast.parse(text).body
                         if isinstance(node, ast.FunctionDef) and node.name == name))


def connect(path, mode):
    db = sqlite3.connect(path.as_uri() + "?mode=" + mode, uri=True, isolation_level=None)
    db.execute("PRAGMA query_only=ON" if mode == "ro" else "PRAGMA synchronous=FULL")
    return db


def store(path, filename, value):
    (path / filename).write_bytes(encode(value))


class Clock:
    def set(self, *values):
        self.samples = iter(values)

    def monotonic_ns(self):
        return next(self.samples)


class Fixture:
    def __init__(self, path, *, decisions=10, source="SYNTH-NORTH", session="GEN-9-SEG-2",
                 offset=300, epoch_label="synthetic-epoch", moves=("0.011", "-0.017", "0.004"),
                 signals=None, ranks=None, context=None, interrupt=None):
        self.path = path
        path.mkdir()
        self.db = path / "fixture.sqlite"
        self.scope = dict(source=source, session=session, evidence="SYNTHETIC_ONLY",
                          cadence_seconds=60, product="SPOT")
        self.epoch = {"synthetic_marker": epoch_label}
        self.rows = []
        self.chosen_read_lengths = []
        self.clock = Clock()
        self.signals = signals or (lambda origin, expr: (origin % 3 != 0 if expr == self.first
                                                         else origin % 3 == 0))
        self.ranks = ranks or (lambda origin, expr, target: 3 if target and origin % 4 in (0, 1)
                               else 4 if not target and origin % 4 == 2 else -2)
        self.context = context or (lambda origin: "VALID")
        self.last_expr = self.origin = None
        self.names = ("synthetic-blue", "synthetic-red")
        self.make_functions()
        with closing(sqlite3.connect(self.db)) as db:
            db.execute(SCHEMA)
        extra = self.make_rows(offset, decisions, moves)
        c = self.rows[48]["witness"] + 10
        raw_preheat = copy.deepcopy(self.rows[:49])
        for item in raw_preheat:
            item["event"]["record_index"] += 1
        snap = dict(rows=[extra] + raw_preheat, offset=offset - 1,
                    next_source_index=self.rows[49]["source_index"])
        preheat, cursor = self.observer["prepare_preheat"](snap, c)
        assert preheat == self.rows[:49]
        self.clock.set(c + 1, c + 2)
        auth = self.observer["durable_preheat"](path, preheat, cursor, c, self.epoch,
                                                store, lambda: None)
        self.marker = (path / "preheat-marker.private.json").read_bytes()
        self.arm = (path / "preheat-armed.private.json").read_bytes()
        for item in self.rows[49:49 + decisions]:
            i = item["event"]["record_index"]
            w = item["witness"]
            self.clock.set(*([w + 3] if i >= 52 else []), w + 8, w + 9)
            if i == 50:
                boot = self.observer["fresh_bootstrap"](preheat, item,
                                                         auth["durable_arm_completion_mono_ns"])
                result = self.observer["warmup"](SimpleNamespace(**self.consumer), boot)
                result["state"]["preheat_authority"] = copy.deepcopy(auth)
                result["receipt"]["preheat_authority"] = copy.deepcopy(auth)
            else:
                result = self.observer["advance_next"](SimpleNamespace(**self.consumer),
                                                       self.db, item)
            result["receipt"]["observer_compute"] = dict(start=w + 1, end=w + 6,
                                                           local_monotonic_only=True)
            checks = itertools.count(1)

            def guard():
                if interrupt is not None and i == 49 + decisions and next(checks) == interrupt:
                    raise InterruptedError("synthetic cutoff")

            try:
                self.observer["persist"](self.db, item, result["state"], result["receipt"], guard)
            except InterruptedError:
                break

    def make_functions(self):
        env = {"economic": {"step": STEP}, "ast": {"PRIM": {}}}
        entries = {name: {"identity": name, "family": "synthetic"} for name in self.names}
        rig = SimpleNamespace(eval_series=self.eval_series,
                              validate_expression=lambda expr, *_: ("b", 0, 0, [expr]))
        consumer = dict(copy=copy, math=math, random=random, st=statistics, Decimal=Decimal,
                        COST=float(FEE), START=50, SCOPE=SCOPE, paired=PUBLIC_PAIRED, dig=digest,
                        time=self.clock, env=env, entries=entries, r3=rig, eligible=set(entries),
                        bank_features=lambda rows: len(rows),
                        feature_snapshot=lambda rows, _bank, _priority, recipe: dict(
                            status=self.context(len(rows)), recipe=recipe,
                            raw={name: None for name in entries}, selected=list(entries)),
                        distance=lambda a, b: 0 if a["status"] == b["status"] == "VALID" else None,
                        strategy=SimpleNamespace(estimate=self.estimate))
        # Exactly the candidate truncation and bounds edits made by the public observer.
        patch_env = {"raw": CONSUMER_TEXT, "MAX_REFERENCE_BARS": 240, "MAX_POPULATION": 16}
        extract(OBSERVER_TEXT, ["need", "once"], patch_env)
        build = next(node for node in ast.parse(OBSERVER_TEXT).body
                     if isinstance(node, ast.FunctionDef) and node.name == "build_consumer")
        edits = [node for node in build.body if isinstance(node, ast.Assign)
                 and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name)
                 and node.value.func.id == "once"]
        assert len(edits) == 6
        exec(compile(ast.Module(body=edits, type_ignores=[]), "<public edits>", "exec"), patch_env)
        patched_text = patch_env["raw"]
        consumer.update(MAX_BARS=240, MAX_POP=16)
        extract(patched_text, ["need", "init", "event_check", "tuples", "candidate_id", "step",
                               "advance"], consumer)
        ids = {consumer["candidate_id"]({"source": self.scope["source"],
                                         "session": self.scope["session"]}, name): name
               for name in self.names}
        self.by_id = ids
        self.first = ids[min(ids)]
        self.second = ids[max(ids)]
        consumer["seed_generator"] = lambda rng: lambda *_: next(self.generated, self.first)
        self.generated = iter((self.second, self.first))
        observer = dict(json=json, copy=copy, time=self.clock, connect=connect)
        extract(OBSERVER_TEXT, ["need", "h", "canon", "obj", "previous", "check_source_step",
                                "persist", "prepare_preheat", "durable_preheat", "fresh_bootstrap",
                                "warmup", "advance_next"], observer)
        observer["hashlib"] = hashlib
        self.consumer, self.observer = consumer, observer

    def eval_series(self, expr, end, *_):
        self.last_expr, self.origin = expr, end
        # Distinct preheat trajectories make native behavior de-duplication deterministic.
        past = [expr == self.first] * (end - 1)
        return past + [self.signals(end, expr)]

    def estimate(self, _step, _weights, target, past):
        self.chosen_read_lengths.append((self.origin, len(past)))
        val = self.ranks(self.origin, self.last_expr, target)
        return None if val is None else (val,)

    def make_rows(self, offset, decisions, moves):
        close = Decimal("100")
        raw = []
        for i in range(50 + decisions + 1):
            if i >= 52:
                close = (close * (1 + Decimal(moves[(i - 52) % len(moves)]))).quantize(
                    Decimal("0.0000000001"))
            receive = 1_000_000 + i * 200
            opened = 60_000 * (offset + i)
            v = str(close)
            event = dict(session_id=self.scope["session"], record_index=i, received_mono_ns=receive,
                         open_ms=opened, event_ms=opened + 59_999, open=v, high=v, low=v,
                         close=v, base_qty="7", source=self.scope["source"], prior_witness=None)
            raw.append(dict(event=event, source_index=offset + i, seq=100 + 3 * (offset + i),
                            witness=receive + 5))
        extra = raw[0]
        extra["event"]["record_index"] = 1
        self.rows = raw[1:]
        return extra

    def run(self, **kw):
        args = dict(scope=self.scope, epoch=self.epoch, marker_bytes=self.marker, arm_bytes=self.arm,
                    expected_fee=float(FEE), step=STEP, terminal="INTERRUPTED")
        source = kw.pop("rows", self.rows)
        args.update(kw)
        with closing(connect(self.db, "ro")) as db:
            db.execute("BEGIN")
            return ANALYSIS.analyze_window(db, iter(source), **args)

    def edit(self, i, field, modify):
        assert field in ("receipt", "state")
        with closing(connect(self.db, "rw")) as db:
            row = json.loads(db.execute(f"SELECT {field} FROM commits WHERE i=?", (i,)).fetchone()[0])
            modify(row)
            db.execute(f"UPDATE commits SET {field}=? WHERE i=?", (encode(row), i))

    def sql(self, query, args=()):
        with closing(connect(self.db, "rw")) as db:
            db.execute(query, args)


def rational_oracle(fixture, n):
    """Compute controls from the synthetic input script, without reading observer receipts."""
    history = {name: [] for name in ARMS}
    for origin in range(50, 50 + n):
        plans = {candidate: fixture.signals(origin, name) for candidate, name in fixture.by_id.items()}
        scores = [(fixture.ranks(origin, fixture.by_id[cid], signal), cid)
                  for cid, signal in plans.items() if signal is not None]
        positive = [score for score in scores if score[0] is not None and score[0] > 0]
        selected = max(positive)[1] if positive else None
        chosen = random.Random(digest(dict(seed=3032, scope=fixture.scope, origin=origin))).choice(
            [None] + sorted(cid for cid, flag in plans.items() if flag is not None))
        targets = (bool(plans.get(selected)), plans[min(plans)], True, bool(plans.get(chosen)), False)
        move = (Fraction(fixture.rows[origin + 1]["event"]["close"]) /
                Fraction(fixture.rows[origin]["event"]["close"])) - 1
        for arm, target in zip(ARMS, targets):
            values = history[arm]
            turnover = 2 * abs(int(target) - int(values[-1][0] if values else False))
            gross, friction = 1 + int(target) * move, 1 - Fraction(FEE) * turnover
            values.append((target, turnover, gross, friction))
    return history


def direct_bands(returns, lengths, seed):
    """Index each sampled observation directly, independent of the prefix/block sums."""
    rng = random.Random(seed)
    n = len(returns["adaptive"])
    controls = ARMS[1:]
    gaps = {arm: [math.log(float(a[2] * a[3])) - math.log(float(b[2] * b[3]))
                  for a, b in zip(returns["adaptive"], returns[arm])] for arm in controls}
    alpha = 0.05 / (2 * len(controls) * len(lengths))
    result = {arm: {} for arm in controls}
    for length in lengths:
        index_sets = []
        for _ in range(4000):
            start = [rng.randrange(n) for _ in range(math.ceil(n / length))]
            index_sets.append([(start[j // length] + j % length) % n for j in range(n)])
        for arm, values in gaps.items():
            if min(values) == max(values):
                result[arm][length] = None
                continue
            samples = sorted(statistics.fmean(values[j] for j in indices)
                             for indices in index_sets)
            q = []
            for p in (alpha, 1 - alpha):
                i, f = divmod((len(samples) - 1) * p, 1)
                i = int(i)
                q.append(samples[i] * (1 - f) + samples[i + 1] * f)
            result[arm][length] = q
    return result


class ColdChecks(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(prefix="df-fr-synthetic-", dir=WORK)
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name)
        self.counter = itertools.count()

    def fixture(self, **kw):
        return Fixture(self.scratch / str(next(self.counter)), **kw)

    def hold(self, result, reason):
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertEqual(result["reason"], reason)
        self.assertFalse(result["contrasts"])
        self.assertEqual(result["diagnosis"]["identifiable_root_cause"], "UNKNOWN")

    def test_01_five_arms_against_rational_economics(self):
        fixture = self.fixture(decisions=17)
        before = fixture.db.read_bytes()
        result = fixture.run()
        self.assertEqual(before, fixture.db.read_bytes())
        self.assertEqual(result["status"], "DESCRIPTIVE_COMMON_PREFIX", result)
        self.assertEqual((result["witnessed_decisions"], result["mature_intervals"],
                          result["paired_intervals"], result["pending_unscored"]), (17, 15, 15, 2))
        oracle = rational_oracle(fixture, 15)
        logs = {}
        for arm, values in oracle.items():
            wealth = peak = Fraction(1)
            drawdown = Fraction(0)
            for _, _, gross, friction in values:
                wealth *= gross * friction
                peak = max(wealth, peak)
                drawdown = min(drawdown, wealth / peak - 1)
            metric = result["arms"][arm]
            self.assertEqual(metric["intervals"], 15)
            self.assertAlmostEqual(metric["net_compounded"], float(wealth - 1), places=12)
            self.assertAlmostEqual(metric["max_period_end_drawdown"], float(drawdown), places=12)
            self.assertEqual(metric["turnover_l1_sum"], sum(row[1] for row in values))
            self.assertAlmostEqual(metric["mean_target_risk"], sum(row[0] for row in values) / 15)
            logs[arm] = [math.log(float(math.prod(row[i] for row in values))) for i in (2, 3)]
        for arm, contrast in result["contrasts"].items():
            gross, fee = (a - b for a, b in zip(logs["adaptive"], logs[arm]))
            self.assertAlmostEqual(contrast["gross_log_delta"], gross, places=12)
            self.assertAlmostEqual(contrast["fee_log_delta"], fee, places=12)
            self.assertAlmostEqual(contrast["net_log_delta"], gross + fee, places=12)
            self.assertAlmostEqual(contrast["mean_net_log_delta"], (gross + fee) / 15, places=12)
            self.assertAlmostEqual(contrast["observed_net_compounded_delta"],
                                   result["arms"]["adaptive"]["net_compounded"] -
                                   result["arms"][arm]["net_compounded"], places=12)
        self.assertEqual(result["arms"]["cash"]["net_compounded"], 0)

    def test_02_modeled_cost_can_erase_positive_gross(self):
        fx = self.fixture(decisions=4, moves=("0.003", "-0.001"),
                          signals=lambda i, _: i == 50, ranks=lambda i, *_: 2 if i == 50 else -1)
        cash = fx.run()["contrasts"]["cash"]
        self.assertGreater(cash["gross_log_delta"], 0)
        self.assertLess(cash["net_log_delta"], 0)
        self.assertEqual(cash["cost_effect"], "GROSS_EDGE_ERASED_BY_MODELED_COST")

    def test_03_common_prefix_stops_and_does_not_resume(self):
        fixed = default_fixed_name()
        fx = self.fixture(signals=lambda i, name: None if i == 52 and name == fixed else
                          (i % 2 == 0 if name == fixed else i % 2 != 0))
        result = fx.run()
        self.assertEqual((result["mature_intervals"], result["paired_intervals"],
                          result["unpaired_mature_tail"]), (8, 2, 6))
        self.assertEqual(result["first_unpaired_arms"], ["fixed"])
        self.assertTrue(all(row["intervals"] == 2 for row in result["arms"].values()))
        start = copy.deepcopy(result["contrasts"])
        # Validly replayed mature tail is still checked after the common prefix has stopped.
        fx.edit(57, "receipt", lambda r: r["settlement"].update(movement=0.25))
        self.assertTrue(start)
        self.hold(fx.run(), "SETTLEMENT_BINDING")

    def test_04_empty_first_lock_differs_from_measured_zero(self):
        fx = self.fixture(decisions=10, signals=lambda i, _: None if i == 50 else False)
        result = fx.run()
        self.assertEqual(result["reason"], "FIRST_UNPAIRED_ARM")
        self.assertEqual(result["paired_intervals"], 0)
        self.assertFalse(result["contrasts"])
        self.assertTrue(all(metric["net_compounded"] is None and
                            metric["mean_target_risk"] is None for metric in result["arms"].values()))
        now = self.fixture(decisions=2).run()
        self.assertEqual((now["reason"], now["pending_unscored"]),
                         ("NO_MATURE_SETTLEMENTS", 2))
        empty = self.fixture(decisions=0)
        self.hold(empty.run(), "NO_WITNESSED_DECISIONS")

    def test_05_durable_tail_and_late_interior(self):
        whole = self.fixture().run()
        for stage in (2, 3):
            fx = self.fixture(interrupt=stage)
            result = fx.run()
            self.assertEqual((result["witnessed_decisions"], result["paired_intervals"],
                              result["pending_unscored"], result["unwitnessed_tail"]), (9, 7, 2, 1))
            self.assertEqual(result["mature_intervals"], whole["mature_intervals"] - 1)
        interior = self.fixture()
        interior.sql("UPDATE commits SET witness_done=NULL WHERE i=52")
        self.hold(interior.run(), "INTERNAL_UNWITNESSED_COMMIT")
        late = self.fixture()
        late.sql("UPDATE commits SET witness_done=? WHERE i=50",
                 (late.rows[50]["event"]["received_mono_ns"],))
        self.hold(late.run(), "DURABLE_CLOCK")

    def test_06_cross_source_epoch_and_same_session_different_window(self):
        fx = self.fixture()
        cross = self.fixture(source="SYNTH-SOUTH")
        self.hold(fx.run(rows=cross.rows, marker_bytes=cross.marker, arm_bytes=cross.arm),
                  "SOURCE_EPOCH_BINDING")
        self.hold(fx.run(epoch={"synthetic_marker": "other"}), "SOURCE_EPOCH_BINDING")
        shifted = self.fixture(offset=600)
        self.hold(fx.run(rows=shifted.rows, marker_bytes=shifted.marker, arm_bytes=shifted.arm),
                  "SOURCE_COMMIT_JOIN")
        splice = copy.deepcopy(fx.rows)
        splice[52]["event"]["session_id"] = "GEN-9-SEG-3"
        self.hold(fx.run(rows=splice), "SOURCE_IDENTITY")
        splice = copy.deepcopy(fx.rows)
        splice[52]["source_index"] += 2
        self.hold(fx.run(rows=splice), "SOURCE_GAP")
        self.hold(fx.run(rows=fx.rows[:58]), "SOURCE_MATCH_MISSING")

    def test_07_conflicting_receipts_feedback_and_connection_are_rejected(self):
        mutations = [
            ("receipt", lambda r: r.update(settlement=None), "MATURE_SETTLEMENT_MISSING"),
            ("receipt", lambda r: r["settlement"]["paired"]["arms"]["cash"].update(net=.03),
             "CONTROL_ECONOMIC_PARITY"),
            ("receipt", lambda r: r["decision"].update(mature_feedback=123),
             "DECISION_OR_FEEDBACK_CLOCK"),
            ("receipt", lambda r: r["decision"]["paired_draft"].update(random_id="FORGED"),
             "FIVE_ARM_PRELOCK"),
            ("state", lambda r: r["feedback"].clear(), "FEEDBACK_CHECKPOINT_PARITY"),
        ]
        for field, mutate, reason in mutations:
            with self.subTest(reason=reason):
                fx = self.fixture()
                fx.edit(53, field, mutate)
                self.hold(fx.run(), reason)
        fx = self.fixture()
        fx.edit(50, "receipt", lambda r: r.update(settlement={"synthetic": True}))
        self.hold(fx.run(), "IMMATURE_SETTLEMENT")
        with closing(sqlite3.connect(fx.db)) as conn:
            conn.execute("BEGIN")
            self.hold(ANALYSIS.analyze_window(conn, fx.rows, scope=fx.scope, epoch=fx.epoch,
                                             marker_bytes=fx.marker, arm_bytes=fx.arm,
                                             expected_fee=float(FEE), step=STEP),
                      "READ_ONLY_SNAPSHOT_REQUIRED")

    def test_08_hindsight_skipped_risk_and_ranked_cash_are_not_root_cause(self):
        fixed = default_fixed_name()
        fx = self.fixture(decisions=8, moves=("0.035", "-0.065"), signals=lambda i, name:
                          name == fixed, ranks=lambda i, _, target: 1 if target else
                          (3 if i % 2 == 0 else -1))
        result = fx.run()
        d = result["diagnosis"]
        self.assertEqual(d["selection"]["ranked_risky_plan_skipped"], 3)
        self.assertEqual(d["selection"]["ex_post_risky_plan_net_better"], 3)
        self.assertEqual(d["selection"]["ex_post_cash_net_better"], 3)
        self.assertGreater(d["selection"]["observed_one_step_choice_regret_log_sum"], 0)
        self.assertEqual(d["selection"]["selection_causal_effect"], "UNKNOWN")
        self.assertIn("ONE_STEP_ONLY_NOT_TRADABLE", d["selection"]["counterfactual"])
        self.assertEqual(d["matching"]["market_context_causal_effect"], "UNKNOWN")
        self.assertEqual(d["supply"]["unobserved_candidate_universe"], "UNKNOWN")
        self.assertEqual(d["identifiable_root_cause"], "UNKNOWN")
        self.assertEqual(set(result["arms"]), set(ARMS))

    def test_09_scored_rows_are_intervals_not_candidate_feedback(self):
        fx = self.fixture(decisions=33)
        with closing(connect(fx.db, "ro")) as db:
            state = json.loads(db.execute("SELECT state FROM commits ORDER BY i DESC").fetchone()[0])
        feedback = state["feedback"]
        self.assertGreater(len(feedback), 31)
        self.assertEqual(len({row["origin"] for row in feedback}), 31)
        plan = ANALYSIS.Plan(31, 1, (2, 3), seed=514)
        result = fx.run(terminal="NORMAL_VERIFIED", plan=plan)
        self.assertEqual(result["paired_intervals"], 31)
        self.assertEqual(result["uncertainty"]["replicates"], 4000)
        self.assertEqual(set(result["uncertainty"]["contrasts"]), set(ARMS) - {"adaptive"})
        self.assertEqual(result["uncertainty"]["prospective_replication"], "UNKNOWN")
        manual = direct_bands(rational_oracle(fx, 31), (2, 3), 514)
        for arm, bands in manual.items():
            actual = result["uncertainty"]["contrasts"][arm]["block_percentile_bands"]
            for length, band in bands.items():
                if band is None:
                    self.assertIsNone(actual[length])
                    continue
                for got, expected in zip(actual[length], band):
                    self.assertAlmostEqual(got, expected, places=12)
        replay = fx.run(terminal="NORMAL_VERIFIED", plan=plan)
        self.assertEqual(result, replay)

    def test_10_uncertainty_gates_at_actual_entry_point(self):
        fx = self.fixture(decisions=27)
        Plan = ANALYSIS.Plan
        variants = [
            ({}, "NO_PREDECLARED_PLAN"),
            (dict(plan=Plan(25, 1, (2,))), "FIXED_HORIZON_OR_PRELOCK_UNVERIFIED"),
            (dict(terminal="NORMAL_VERIFIED", plan=Plan(24, 1, (2,))),
             "FIXED_HORIZON_OR_PRELOCK_UNVERIFIED"),
            (dict(terminal="NORMAL_VERIFIED", plan=Plan(25, fx.rows[49]["event"]["received_mono_ns"],
                                                     (2,))), "FIXED_HORIZON_OR_PRELOCK_UNVERIFIED"),
            (dict(terminal="NORMAL_VERIFIED", plan=Plan(25, 1, (2, 3))),
             "BLOCK_SUPPORT_OR_PLAN_INVALID"),
        ]
        for args, reason in variants:
            self.assertEqual(fx.run(**args)["uncertainty"]["reason"], reason)
        strict = fx.run(terminal="NORMAL_VERIFIED", plan=Plan(25, 1, (2,), 10.0))
        self.assertEqual(strict["uncertainty"]["status"], "UNKNOWN")
        self.assertTrue(all(r["direction"] == "UNKNOWN"
                            for r in strict["uncertainty"]["contrasts"].values()))
        zero = self.fixture(decisions=27, signals=lambda *_: False)
        degenerate = zero.run(terminal="NORMAL_VERIFIED", plan=Plan(25, 1, (2,)))
        self.assertEqual(degenerate["uncertainty"]["contrasts"]["cash"]["block_percentile_bands"],
                         {2: None})
        partial = self.fixture(decisions=28, interrupt=3)
        self.assertEqual(partial.run(terminal="NORMAL_VERIFIED", plan=Plan(25, 1, (2,)))
                         ["uncertainty"]["reason"], "FIXED_HORIZON_OR_PRELOCK_UNVERIFIED")

    def test_11_counterexample_context_receipt_conflicts_with_snapshot(self):
        fx = self.fixture()
        clean = fx.run()
        fx.edit(50, "receipt", lambda r: r["decision"].update(state_status="SYNTH-CONFLICT"))
        conflict = fx.run()
        self.assertEqual(clean["status"], conflict["status"])
        self.assertEqual(clean["contrasts"], conflict["contrasts"])
        a = clean["diagnosis"]["matching"]
        b = conflict["diagnosis"]["matching"]
        self.assertEqual(b["context_not_valid"], a["context_not_valid"] + 1)
        self.assertEqual(b["market_context_causal_effect"], "UNKNOWN")
        self.assertEqual(conflict["diagnosis"]["identifiable_root_cause"], "UNKNOWN")

    def test_12_counterexample_plan_reuse_and_terminal_are_external_attestations(self):
        signals = lambda _i, name: name != default_fixed_name()
        ranks = lambda i, _, target: 1 if target and i % 2 == 0 else -1
        fx = self.fixture(decisions=42, moves=("0.16", "-0.12"), signals=signals, ranks=ranks)
        next_window = self.fixture(decisions=42, offset=700, epoch_label="separate-synthetic-epoch",
                                   moves=("-0.12", "0.16"), signals=signals, ranks=ranks)
        # Same backdated object after inspecting both prefixes. The API cannot verify attestation.
        fx.run()
        next_window.run()
        reused = ANALYSIS.Plan(40, 1, (2, 3))
        results = [window.run(terminal="NORMAL_VERIFIED", plan=reused)
                   for window in (fx, next_window)]
        self.assertTrue(all(r["uncertainty"]["replicates"] == 4000 for r in results))
        self.assertNotEqual(results[0]["contrasts"], results[1]["contrasts"])
        self.assertEqual(results[0]["uncertainty"]["status"],
                         "LOCAL_POSITIVE_VS_ALL_CONTROLS_UNDER_BLOCK_ASSUMPTIONS")
        self.assertEqual(results[1]["uncertainty"]["status"], "UNKNOWN")
        self.assertTrue(all(r["uncertainty"]["prospective_replication"] == "UNKNOWN"
                            for r in results))

    def test_13_observed_supply_is_not_the_candidate_universe(self):
        fixed = default_fixed_name()

        def signals(i, name):
            if name == fixed:
                return False
            return None if i in (51, 52) else i >= 53

        fx = self.fixture(decisions=12, signals=signals, ranks=lambda *_: None,
                          context=lambda i: "VALID" if i % 2 == 0 else "SYNTH-NO-CONTEXT")
        result = fx.run()
        self.assertEqual(result["paired_intervals"], 10)
        d = result["diagnosis"]
        self.assertEqual(d["supply"]["unknown_candidate_signal"], 2)
        self.assertGreater(d["supply"]["risky_signal_on_truncated_path"], 0)
        self.assertEqual(d["supply"]["unobserved_candidate_universe"], "UNKNOWN")
        self.assertEqual(d["matching"]["context_not_valid"], 5)
        self.assertEqual(d["matching"]["market_context_causal_effect"], "UNKNOWN")
        self.assertEqual(d["identifiable_root_cause"], "UNKNOWN")

    def test_14_query_only_is_not_a_proof_of_read_only_open(self):
        fx = self.fixture()
        with closing(connect(fx.db, "rw")) as db:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            result = ANALYSIS.analyze_window(db, fx.rows, scope=fx.scope, epoch=fx.epoch,
                                             marker_bytes=fx.marker, arm_bytes=fx.arm,
                                             expected_fee=float(FEE), step=STEP,
                                             terminal="INTERRUPTED")
        self.assertEqual(result, fx.run())

    def test_15_interrupted_reconstruction_and_input_scope(self):
        fx = self.fixture(decisions=47)
        r = fx.run()
        self.assertEqual((r["terminal"], r["witnessed_decisions"], r["mature_intervals"],
                          r["paired_intervals"], r["pending_unscored"]),
                         ("INTERRUPTED", 47, 45, 45, 2))
        self.assertEqual(r["uncertainty"]["reason"], "NO_PREDECLARED_PLAN")
        for kw, reason in [
            (dict(expected_fee=0.002), "OBSERVER_FEE_CAP_SEED"),
            (dict(scope=dict(fx.scope, cadence_seconds=120)), "SCOPE_OR_TERMINAL"),
            (dict(scope=dict(fx.scope, product="SYNTH-DERIVATIVE")), "SCOPE_OR_TERMINAL"),
            (dict(arm_bytes=encode(dict(json.loads(fx.arm), marker_sha256="wrong"))),
             "PREHEAT_BINDING"),
        ]:
            self.hold(fx.run(**kw), reason)


def default_fixed_name():
    names = ("synthetic-blue", "synthetic-red")
    scope = dict(source="SYNTH-NORTH", session="GEN-9-SEG-2")
    return min(names, key=lambda name: digest(dict(scope=scope, cadence=60,
                                                    grammar="MINUTE_TYPED_R3_V1",
                                                    ast=name, descriptors=[name])))


def read_bundle(args):
    global ANALYSIS, PUBLIC_PAIRED, STEP, CONSUMER_TEXT, OBSERVER_TEXT, WORK, SCOPE
    WORK = args.work.resolve()
    CONSUMER_TEXT = (args.public_source_dir / "pinned_consumer.py").read_text(encoding="utf-8")
    OBSERVER_TEXT = (args.public_source_dir / "observer.py").read_text(encoding="utf-8")
    paired_path = args.public_source_dir / "pinned_paired.py"
    faber_text = (args.public_source_dir / "pinned_faber.py").read_text(encoding="utf-8")
    if hashlib.sha256(args.archive.read_bytes()).hexdigest() != REVIEWED_ARCHIVE_SHA256:
        raise ValueError("The archive differs from the reviewed source-only ZIP")
    with zipfile.ZipFile(args.archive) as archive:
        assert archive.read(f"{PACKAGE}/_paired.py").decode() == paired_path.read_text(encoding="utf-8")
        faber = archive.read(f"{PACKAGE}/_faber.py").decode()
        for name in ("step", "qtile"):
            assert function_tree(faber_text, name) == function_tree(faber, name)
        wiring = archive.read(f"{PACKAGE}/_native_fixture.py").decode()
        for name in ("init", "event_check", "tuples", "step", "advance"):
            assert function_tree(CONSUMER_TEXT, name) == function_tree(wiring, name)
        for name in ("previous", "persist", "warmup"):
            assert function_tree(OBSERVER_TEXT, name) == function_tree(wiring, name)
    sys.path.insert(0, str(args.archive.resolve()))
    ANALYSIS = __import__(PACKAGE, fromlist=["analyze_window"])
    env = {}
    extract(faber_text, ["step"], env)
    STEP = env["step"]
    spec = importlib.util.spec_from_file_location("review_pinned_paired", paired_path)
    PUBLIC_PAIRED = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(PUBLIC_PAIRED)
    assignment = next(node for node in ast.parse(CONSUMER_TEXT).body
                      if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                      and node.targets[0].id == "SCOPE")
    SCOPE = ast.literal_eval(assignment.value)
    print("Pinned parity: paired bytes, Faber ASTs, and 8 native function ASTs match", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path, help="author's reviewed ZIP")
    parser.add_argument("--public-source-dir", required=True, type=Path,
                        help="directory of four pinned public Python files, as documented")
    parser.add_argument("--work", required=True, type=Path,
                        help="local scratch directory for temporary synthetic SQLite files")
    arguments = parser.parse_args()
    read_bundle(arguments)
    unittest.main(argv=[sys.argv[0]], verbosity=2)
