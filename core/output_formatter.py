"""
Z.Grader Output Formatter
==========================
Converts GradingResult to the required JSON/CSV output format.
"""

import json
import csv
import logging
from pathlib import Path

logger = logging.getLogger("zgrader.output_formatter")


class OutputFormatter:
    def __init__(self, config: dict = None):
        self.config = config or {}

    def format(self, result) -> dict:
        """Convert GradingResult to the standard output JSON schema."""

        task_scores = []
        for ts in result.task_scores:
            task_scores.append(
                {
                    "task_id": ts.task_id,
                    "max_points": ts.max_points,
                    "awarded_points": round(ts.awarded_points, 1),
                    "feedback": ts.feedback,
                    "confidence": round(ts.confidence, 2),
                    "hitl_flag": ts.hitl_flag,
                    "hitl_reason": ts.hitl_reason if ts.hitl_flag else None,
                }
            )

        output = {
            "student_id": result.student_id,
            "total_marks": round(result.total_marks, 1),
            "percentage": round(result.percentage, 1),
            "task_scores": task_scores,
            "overall_feedback": result.overall_feedback,
            "processing_errors": result.processing_errors,
            "hitl_flagged": result.hitl_flagged,
            "injection_suspected": result.injection_suspected,
        }

        # Include sanitization log if configured
        if self.config.get("output", {}).get("include_sanitization_log", True):
            output["sanitization_log"] = result.sanitization_log

        # Include reasoning trace if configured
        if self.config.get("output", {}).get("include_reasoning_trace", True):
            output["reasoning_trace"] = []
            for ts in result.task_scores:
                for cs in ts.criteria_scores:
                    output["reasoning_trace"].append(
                        {
                            "task_id": ts.task_id,
                            "criterion_id": cs.criterion_id,
                            "pass1_reasoning": cs.reasoning,
                            "pass1_score": cs.awarded_points,
                            "pass2_adjustment": cs.pass2_adjustment,
                            "pass2_reasoning": cs.pass2_reasoning,
                            "final_score": cs.final_points,
                        }
                    )

        return output

    def save_json(self, result, filepath: Path):
        """Save result as JSON file."""
        output = self.format(result)
        filepath.write_text(json.dumps(output, indent=2, ensure_ascii=False))
        logger.info(f"Saved JSON result to {filepath}")

    def save_csv(self, results: list, filepath: Path):
        """Save multiple results as CSV (one row per student)."""
        rows = []
        for result in results:
            row = {
                "student_id": result.get("student_id", ""),
                "total_marks": result.get("total_marks", 0),
                "percentage": result.get("percentage", 0),
                "overall_feedback": result.get("overall_feedback", ""),
                "hitl_flagged": result.get("hitl_flagged", False),
            }
            # Flatten task scores
            for ts in result.get("task_scores", []):
                tid = ts["task_id"]
                row[f"{tid}_awarded"] = ts["awarded_points"]
                row[f"{tid}_max"] = ts["max_points"]
                row[f"{tid}_confidence"] = ts.get("confidence", "")
            rows.append(row)

        if rows:
            fieldnames = list(rows[0].keys())
            with open(filepath, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)
            logger.info(f"Saved CSV results to {filepath}")
