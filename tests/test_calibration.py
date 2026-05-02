"""
Z.Grader Calibration Test
==========================
Compares LLM grading against human-graded exemplars.
Produces a calibration report with metrics.
"""

import json
import statistics
from pathlib import Path


def run_calibration(
    exemplars_path: str = "config/calibration_exemplars.json",
    rubric_path: str = "config/rubric_schema.json",
):
    """Run calibration: grade exemplars and compare to human grades."""

    from core.orchestrator import GradingOrchestrator
    import openai

    orchestrator = GradingOrchestrator()
    orchestrator.set_llm_client(openai.OpenAI())

    with open(exemplars_path) as f:
        exemplars = json.load(f)

    with open(rubric_path) as f:
        rubric = json.load(f)

    # Create temp files from exemplar excerpts and grade them
    results = []

    for task_id, task_exemplars in exemplars["exemplars"].items():
        for ex in task_exemplars:
            # Create temp submission file
            import tempfile

            tmp = Path(tempfile.mktemp(suffix=".sh"))
            tmp.write_text(ex["submission_excerpt"])

            try:
                grade = orchestrator.grade_student(tmp)
                llm_score = grade["total_marks"]
                human_score = ex["human_grade"]
                max_score = ex["max_points"]

                difference = llm_score - human_score
                pct_diff = (difference / max_score) * 100

                results.append(
                    {
                        "exemplar_id": ex["exemplar_id"],
                        "task_id": task_id,
                        "llm_score": llm_score,
                        "human_score": human_score,
                        "max_score": max_score,
                        "difference": difference,
                        "pct_difference": pct_diff,
                        "quality": ex["exemplar_id"].split("-")[-1],
                    }
                )

                print(
                    f"  {ex['exemplar_id']}: LLM={llm_score:.1f}, "
                    f"Human={human_score}, Diff={difference:+.1f} ({pct_diff:+.1f}%)"
                )
            finally:
                tmp.unlink(missing_ok=True)

    # Compute calibration metrics
    if results:
        diffs = [r["difference"] for r in results]
        abs_diffs = [abs(d) for d in diffs]
        pct_diffs = [r["pct_difference"] for r in results]

        # Systematic bias check
        mean_diff = statistics.mean(diffs)
        bias_direction = "over-scoring" if mean_diff > 0 else "under-scoring"

        report = {
            "total_exemplars": len(results),
            "mean_difference": round(mean_diff, 2),
            "mean_absolute_difference": round(statistics.mean(abs_diffs), 2),
            "max_difference": round(max(abs_diffs), 2),
            "systematic_bias": bias_direction,
            "bias_magnitude_pct": round(abs(statistics.mean(pct_diffs)), 1),
            "per_quality": {},
        }

        # Per-quality analysis
        for quality in ["EXCELLENT", "AVERAGE", "POOR"]:
            quality_results = [r for r in results if r["quality"] == quality]
            if quality_results:
                q_diffs = [r["difference"] for r in quality_results]
                report["per_quality"][quality] = {
                    "mean_difference": round(statistics.mean(q_diffs), 2),
                    "count": len(quality_results),
                }

        print("\n" + "=" * 50)
        print("CALIBRATION REPORT")
        print("=" * 50)
        print(json.dumps(report, indent=2))

        if report["bias_magnitude_pct"] > 10:
            print("\n⚠️  WARNING: Systematic bias detected!")
            print(
                f"   LLM tends to {bias_direction} by ~{report['bias_magnitude_pct']}%"
            )
            print("   Consider adjusting rubric or adding more exemplars.")

        return report

    return None


if __name__ == "__main__":
    run_calibration()
