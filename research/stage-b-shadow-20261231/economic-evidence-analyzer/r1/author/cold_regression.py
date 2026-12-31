"""Run the preserved cold review's synthetic fixtures against both DF-FR revisions."""
import argparse
import importlib.util
import sys
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch


def load_from_file(name, path, *, package=False):
    spec = importlib.util.spec_from_file_location(
        name, path, submodule_search_locations=[str(path.parent)] if package else None)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("reviewer", "archive", "public-source-dir", "work"):
        parser.add_argument("--" + option, type=Path, required=True)
    args = parser.parse_args()
    cold = load_from_file("df_fr_preserved_cold", args.reviewer)
    cold.read_bundle(args)
    original = cold.ANALYSIS
    revision_dir = Path(__file__).resolve().parent / "df_fr_shadow_evidence"
    with zipfile.ZipFile(args.archive) as archive:
        for name in ("_paired.py", "_faber.py", "_native_fixture.py"):
            if (revision_dir / name).read_bytes() != archive.read(f"df_fr_shadow_evidence/{name}"):
                raise ValueError(f"R1 changed a pinned extract: {name}")
    revision = load_from_file(
        "df_fr_shadow_evidence_r1", revision_dir / "__init__.py", package=True)
    cold.ANALYSIS = revision

    class RevisionChecks(cold.ColdChecks):
        def run_original(self, fixture, **kwargs):
            with patch.object(cold, "ANALYSIS", original):
                return fixture.run(**kwargs)

        def assert_economic_parity(self, a, b):
            for key in ("status", "witnessed_decisions", "mature_intervals", "paired_intervals",
                        "pending_unscored", "unwitnessed_tail", "lineage", "arms", "contrasts"):
                self.assertEqual(a[key], b[key], key)

        def test_r1_context_conflict_quarantines_only_matching(self):
            fixture = self.fixture()
            baseline = self.run_original(fixture)
            clean = fixture.run()
            self.assert_economic_parity(baseline, clean)
            self.assertEqual(baseline["diagnosis"], clean["diagnosis"])
            fixture.edit(50, "receipt",
                         lambda r: r["decision"].update(state_status="SYNTH-CONFLICT"))
            old = self.run_original(fixture)
            new = fixture.run()
            self.assertEqual(old["diagnosis"]["matching"]["context_not_valid"],
                             baseline["diagnosis"]["matching"]["context_not_valid"] + 1)
            matching = new["diagnosis"]["matching"]
            self.assertEqual(matching["status"], "UNKNOWN")
            self.assertEqual(matching["reason"], "CONTEXT_STATUS_SNAPSHOT_MISMATCH")
            self.assertIsNone(matching["context_not_valid"])
            self.assertEqual(matching["source_time"], "VERIFIED_EXACT_JOIN")
            self.assertEqual(new["diagnosis"]["supply"], baseline["diagnosis"]["supply"])
            self.assertEqual(new["diagnosis"]["selection"], baseline["diagnosis"]["selection"])
            self.assert_economic_parity(baseline, new)

        def test_r1_no_inference_from_the_same_backfilled_plan_across_windows(self):
            signals = lambda _i, name: name != cold.default_fixed_name()
            ranks = lambda i, _, target: 1 if target and i % 2 == 0 else -1
            rising = self.fixture(decisions=42, moves=("0.16", "-0.12"), signals=signals, ranks=ranks)
            falling = self.fixture(decisions=42, offset=700, epoch_label="separate-synthetic-epoch",
                                   moves=("-0.12", "0.16"), signals=signals, ranks=ranks)
            inspected = [window.run() for window in (rising, falling)]
            self.assertNotEqual(inspected[0]["contrasts"], inspected[1]["contrasts"])
            reused = original.Plan(40, 1, (2, 3))
            options = dict(terminal="NORMAL_VERIFIED", plan=reused)
            old = [self.run_original(window, **options) for window in (rising, falling)]
            self.assertTrue(all(r["uncertainty"]["replicates"] == 4000 for r in old))
            self.assertEqual(old[0]["uncertainty"]["status"],
                             "LOCAL_POSITIVE_VS_ALL_CONTROLS_UNDER_BLOCK_ASSUMPTIONS")
            for expected, window in zip(inspected, (rising, falling)):
                new = window.run(**options)
                self.assertEqual(new["terminal"], "UNKNOWN")
                self.assertEqual(new["uncertainty"], {
                    "status": "UNKNOWN", "reason": "PROSPECTIVE_PLAN_AND_TERMINAL_NOT_BOUND",
                    "prospective_replication": "UNKNOWN",
                })
                self.assert_economic_parity(expected, new)

    loader = unittest.TestLoader()
    replaced = {
        "test_09_scored_rows_are_intervals_not_candidate_feedback",
        "test_10_uncertainty_gates_at_actual_entry_point",
        "test_11_counterexample_context_receipt_conflicts_with_snapshot",
        "test_12_counterexample_plan_reuse_and_terminal_are_external_attestations",
    }
    suite = unittest.TestSuite(RevisionChecks(name)
                               for name in loader.getTestCaseNames(RevisionChecks) if name not in replaced)
    return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
