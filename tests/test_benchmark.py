"""Integrity tests for the benchmark manifests, evaluator, and harness.

Run from repo root:  python3 -m unittest discover -s tests -v
Case files are generated first if missing (they are gitignored because
several are intentionally non-UTF-8).
"""

import json
import subprocess
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "benchmark"
sys.path.insert(0, str(ROOT / "src"))

from baselines import pandas_heuristic_clean  # noqa: E402
from evaluate import naive_clean, score  # noqa: E402
from llm_baseline import make_prompt, score_candidates  # noqa: E402
from pipeline import clean as pipeline_clean  # noqa: E402


def _ensure_cases() -> None:
    if not (BENCH / "cases").is_dir() or len(list((BENCH / "cases").glob("*.csv"))) < 72:
        subprocess.run([sys.executable, str(BENCH / "generate_cases.py")], check=True)
    if not (BENCH / "expansion_cases").is_dir() or len(list((BENCH / "expansion_cases").glob("*.csv"))) < 36:
        subprocess.run([sys.executable, str(BENCH / "generate_expansion_cases.py")], check=True)


class BenchmarkIntegrityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _ensure_cases()
        cls.manifest = json.loads((BENCH / "manifest.json").read_text(encoding="utf-8"))
        cls.cases = cls.manifest["cases"]
        cls.split_manifest = json.loads((BENCH / "split_manifest.json").read_text(encoding="utf-8"))

    def test_expanded_case_count(self):
        self.assertEqual(len(self.cases), 72)

    def test_unique_ids_and_files(self):
        ids = [case["id"] for case in self.cases]
        files = [case["file"] for case in self.cases]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(files), len(set(files)))

    def test_all_case_files_exist(self):
        for case in self.cases:
            self.assertTrue((BENCH / case["file"]).is_file(), case["file"])

    def test_expected_outcome_shapes(self):
        for case in self.cases:
            expected = case["expected"]
            self.assertIn(expected["action"], {"accept", "reject"}, case["id"])
            if expected["action"] == "accept":
                self.assertIsInstance(expected["rows"], list, case["id"])
                self.assertTrue(expected["rows"], case["id"])
                width = len(expected["rows"][0])
                self.assertTrue(
                    all(len(row) == width for row in expected["rows"]),
                    case["id"],
                )
            else:
                self.assertTrue(expected["reason"].strip(), case["id"])

    def test_category_coverage(self):
        counts = Counter(case["category"] for case in self.cases)
        self.assertEqual(
            counts,
            {
                "delimiter": 12,
                "encoding": 10,
                "structure": 16,
                "values": 20,
                "edge": 14,
            },
        )

    def test_frozen_split_counts_and_stratification(self):
        assignments = self.split_manifest["assignments"]
        self.assertEqual(len(assignments), 72)
        self.assertEqual({item["id"] for item in assignments}, {case["id"] for case in self.cases})
        self.assertEqual(Counter(item["split"] for item in assignments), {"development": 48, "held_out": 24})
        held = [item for item in assignments if item["split"] == "held_out"]
        self.assertEqual(Counter(item["expected_action"] for item in held), {"accept": 13, "reject": 11})
        self.assertEqual(Counter(item["category"] for item in held), {"delimiter": 4, "encoding": 3, "structure": 5, "values": 7, "edge": 5})

    def test_naive_baseline_result_is_stable(self):
        result = score(naive_clean, "test baseline", quiet=True, split="all")
        self.assertEqual(result["total"], 72)
        self.assertEqual(
            result["counts"],
            {"correct": 29, "safe_reject": 1, "silent_corruption": 42},
        )


class PandasHeuristicBaselineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _ensure_cases()

    def test_development_result_is_stable(self):
        result = score(
            pandas_heuristic_clean,
            "test pandas/heuristic baseline",
            quiet=True,
            split="development",
        )
        self.assertEqual(result["total"], 48)
        self.assertEqual(
            result["counts"],
            {"correct": 48, "safe_reject": 0, "silent_corruption": 0},
        )


class ExpansionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _ensure_cases()
        cls.manifest = json.loads((BENCH / "expansion_manifest.json").read_text(encoding="utf-8"))

    def test_expansion_case_count_and_balance(self):
        cases = self.manifest["cases"]
        self.assertEqual(len(cases), 36)
        self.assertEqual(
            Counter(case["expected"]["action"] for case in cases),
            {"accept": 18, "reject": 18},
        )
        for case in cases:
            self.assertTrue((BENCH / case["file"]).is_file(), case["file"])

    def test_pipeline_expansion_result_is_stable(self):
        result = score(pipeline_clean, "test pipeline", quiet=True, dataset="expansion")
        self.assertEqual(result["total"], 36)
        self.assertEqual(
            result["counts"],
            {"correct": 36, "safe_reject": 0, "silent_corruption": 0},
        )


class PlainLlmHarnessTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _ensure_cases()

    def test_prompt_does_not_leak_expected_outcome_or_filename(self):
        manifest = json.loads((BENCH / "manifest.json").read_text(encoding="utf-8"))
        case = next(case for case in manifest["cases"] if case["id"] == "struct_03")
        prompt = make_prompt(case, "plain")
        self.assertNotIn(case["file"], prompt)
        self.assertNotIn("duplicate header names are ambiguous", prompt)
        self.assertNotIn("struct_03", prompt)

    def test_heldout_scoring_requires_final_flag(self):
        with self.assertRaises(ValueError):
            score_candidates(ROOT / "does-not-exist.jsonl", split="held_out")


if __name__ == "__main__":
    unittest.main()
