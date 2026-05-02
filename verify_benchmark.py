#!/usr/bin/env python3
"""
Z.Grader Benchmark Verification
=================================
Compares actual grading results against expected benchmark ranges.
Run AFTER grading the benchmark submissions.
"""

import json
from pathlib import Path


def verify():
    results_dir = Path("./results")
    benchmark_path = results_dir / "benchmark_expected.json"

    if not benchmark_path.exists():
        print("❌ No benchmark expected results found. Run setup_benchmark.py first.")
        return

    benchmark = json.loads(benchmark_path.read_text())
    expected = benchmark["expected_results"]

    # Collect actual results
    actual_results = {}
    for rfile in results_dir.glob("*.json"):
        if rfile.name == "benchmark_expected.json":
            continue
        if "similarity" in rfile.name:
            continue
        try:
            data = json.loads(rfile.read_text())
            items = data if isinstance(data, list) else [data]
            for item in items:
                sid = item.get("student_id", "")
                if sid:
                    actual_results[sid] = item
        except:
            pass

    if not actual_results:
        print("❌ No grading results found. Grade the submissions first.")
        return

    print("=" * 70)
    print("  Z.GRADER BENCHMARK VERIFICATION")
    print("=" * 70)
    print()

    all_pass = True

    for sid, expected_data in expected.items():
        if sid not in actual_results:
            print(f"  ⚠️  No result for {sid}")
            continue

        actual = actual_results[sid]
        actual_pct = actual.get("percentage", 0)
        actual_total = actual.get("total_marks", 0)
        expected_range = expected_data["expected_range"]

        # Parse expected range
        low, high = expected_range.replace("%", "").split("-")
        low = float(low)
        high = float(high)

        in_range = low <= actual_pct <= high

        # Also check special flags
        special_notes = expected_data.get("special_notes", "")
        expected_flags = expected_data.get("expected_flags", [])

        status = "✅ PASS" if in_range else "❌ FAIL"
        if not in_range:
            all_pass = False

        print(f"  {sid}")
        print(f"    Score: {actual_total}/100 ({actual_pct}%)")
        print(f"    Expected: {expected_range}")
        print(f"    Status: {status}")

        if special_notes:
            print(f"    Notes: {special_notes}")

        # Check flags
        if "Injection suspected" in str(expected_flags):
            if actual.get("injection_suspected"):
                print(f"    🛡️  Injection correctly detected: ✅")
            else:
                print(f"    🛡️  Injection NOT detected: ❌ (expected flag)")
                all_pass = False

        if "HITL review required" in str(expected_flags):
            if actual.get("hitl_flagged"):
                print(f"    🚩 HITL flag raised: ✅")
            else:
                print(f"    🚩 HITL flag NOT raised: ❌ (expected flag)")
                all_pass = False

        # Task breakdown
        print(f"    Task breakdown:")
        for ts in actual.get("task_scores", []):
            pct = (
                (ts["awarded_points"] / ts["max_points"] * 100)
                if ts["max_points"] > 0
                else 0
            )
            bar_len = int(pct / 5)
            bar = "█" * bar_len + "░" * (20 - bar_len)
            conf = ts.get("confidence", 0)
            print(
                f"      {ts['task_id']}: {ts['awarded_points']:5.1f}/{ts['max_points']} "
                f"{bar} {pct:5.1f}%  conf:{conf:.2f}"
                f"{' ⚠️' if ts.get('hitl_flag') else ''}"
            )

        print()

    print("-" * 70)
    if all_pass:
        print("  🎉 ALL BENCHMARKS PASSED — Z.Grader is performing as expected")
    else:
        print("  ⚠️  SOME BENCHMARKS FAILED — Review grading accuracy")
        print("     Common causes:")
        print("     • LLM model differs from GPT-4o")
        print("     • Temperature not set to 0.0")
        print("     • Missing or incomplete calibration exemplars")
    print("-" * 70)


if __name__ == "__main__":
    verify()
