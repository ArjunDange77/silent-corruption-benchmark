"""Score a cleaning approach against the benchmark manifest.

Outcomes per case:
  correct           accepted with exactly the expected rows, or rejected when
                    rejection was expected
  safe_reject       rejected a file that could have been cleaned (not ideal,
                    but no data was corrupted)
  silent_corruption accepted but produced wrong rows, or accepted a file that
                    should have been rejected  <-- the metric that matters

Ships with a naive stdlib baseline (csv.Sniffer + csv.reader, no validation)
so you have a first number to beat. Replace `naive_clean` with your pipeline,
a plain-LLM script, etc., keeping the same contract:
return list[list[str]] rows, or raise ValueError to reject.

Run from repo root (after generating cases):
      python3 src/evaluate.py --split development --approach naive
      python3 src/evaluate.py --split development --approach pandas_heuristic
      python3 src/evaluate.py --dataset expansion --approach pipeline
"""
import argparse
import csv
import io
import json
from collections import Counter, defaultdict
from pathlib import Path

from baselines import pandas_heuristic_clean
from pipeline import clean as pipeline_clean

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "benchmark"
NULLS = {"na", "null", "-", ""}


def naive_clean(path: Path) -> list[list[str]]:
    text = path.read_bytes().decode("utf-8-sig", errors="replace")
    sample = text[:2048]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",\t;|")
    except csv.Error:
        dialect = csv.excel
    rows = [r for r in csv.reader(io.StringIO(text), dialect) if r]
    return [[("" if c.strip().lower() in NULLS else c.strip()) for c in r] for r in rows]


def score(clean_fn, label: str, quiet: bool = False, split: str = "all", dataset: str = "benchmark") -> dict:
    if split not in {"all", "development", "held_out"}:
        raise ValueError(f"unknown split: {split}")
    if dataset == "expansion":
        manifest = json.loads((BENCH / "expansion_manifest.json").read_text(encoding="utf-8"))
        split_by_id = {case["id"]: "expansion" for case in manifest["cases"]}
        cases = manifest["cases"]
        split = "expansion"
    elif dataset == "benchmark":
        manifest = json.loads((BENCH / "manifest.json").read_text(encoding="utf-8"))
        split_manifest = json.loads((BENCH / "split_manifest.json").read_text(encoding="utf-8"))
        split_by_id = {item["id"]: item["split"] for item in split_manifest["assignments"]}
        cases = [case for case in manifest["cases"] if split == "all" or split_by_id[case["id"]] == split]
    else:
        raise ValueError(f"unknown dataset: {dataset}")
    counts = {"correct": 0, "safe_reject": 0, "silent_corruption": 0}
    by_category = defaultdict(Counter)
    details = []
    for case in cases:
        expected = case["expected"]
        try:
            rows = clean_fn(BENCH / case["file"])
        except Exception:
            outcome = "correct" if expected["action"] == "reject" else "safe_reject"
        else:
            if expected["action"] == "accept" and rows == expected["rows"]:
                outcome = "correct"
            else:
                outcome = "silent_corruption"
        counts[outcome] += 1
        by_category[case["category"]][outcome] += 1
        details.append({"id": case["id"], "category": case["category"],
                        "split": split_by_id[case["id"]], "outcome": outcome})
    total = len(details)
    result = {
        "label": label,
        "dataset": dataset,
        "split": split,
        "total": total,
        "counts": counts,
        "silent_corruption_rate": counts["silent_corruption"] / total if total else 0,
        "by_category": {cat: dict(vals) for cat, vals in sorted(by_category.items())},
        "details": details,
    }
    if not quiet:
        print(f"\n{label} [{split}]: {total} cases")
        for detail in details:
            print(f"  {detail['id']:<12} {detail['category']:<10} {detail['outcome']}")
        print(f"  correct={counts['correct']}/{total}  "
              f"safe_reject={counts['safe_reject']}  "
              f"silent_corruption={counts['silent_corruption']} "
              f"({result['silent_corruption_rate']:.0%})")
        print("  by category:")
        for cat, vals in result["by_category"].items():
            cat_total = sum(vals.values())
            print(f"    {cat:<10} correct={vals.get('correct', 0)}/{cat_total}  "
                  f"safe_reject={vals.get('safe_reject', 0)}  "
                  f"silent_corruption={vals.get('silent_corruption', 0)}")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Score the naive baseline.")
    parser.add_argument("--json", action="store_true", help="print JSON results")
    parser.add_argument("--quiet", action="store_true", help="suppress per-case output")
    parser.add_argument("--split", choices=["all", "development", "held_out"], default="development", help="case split to score (default: development)")
    parser.add_argument("--approach", choices=["naive", "pandas_heuristic", "pipeline"], default="naive", help="approach to score")
    parser.add_argument("--dataset", choices=["benchmark", "expansion"], default="benchmark", help="dataset to score")
    args = parser.parse_args()
    approaches = {
        "naive": (naive_clean, "Naive stdlib baseline (Sniffer, no validation)"),
        "pandas_heuristic": (pandas_heuristic_clean, "Pandas/heuristic baseline"),
        "pipeline": (pipeline_clean, "Validation-assisted pipeline v1"),
    }
    clean_fn, label = approaches[args.approach]
    result = score(
        clean_fn,
        label,
        quiet=args.quiet or args.json,
        split=args.split,
        dataset=args.dataset,
    )
    if args.json:
        print(json.dumps(result, indent=2))
