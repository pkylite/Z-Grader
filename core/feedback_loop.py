"""
Z.Grader Feedback Loop
=======================
When a human reviewer overrides AI grading, the correction is saved
as a new calibration exemplar. Over time, this improves AI accuracy.
"""

import json
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger("zgrader.feedback_loop")


class FeedbackLoop:
    """Save human corrections as new exemplars for future grading."""

    EXEMPLARS_PATH = Path("config/calibration_exemplars.json")
    CORRECTIONS_LOG = Path("logs/corrections.json")

    def save_correction(
        self,
        student_id: str,
        corrected_scores: dict,
        reviewer_notes: str,
        reviewer_id: str,
    ):
        """Save a human correction as a new exemplar.

        Args:
            student_id: The student whose grade was corrected.
            corrected_scores: {task_id: new_score} from the reviewer.
            reviewer_notes: Why the correction was made.
            reviewer_id: Who made the correction.
        """
        # Load existing exemplars
        exemplars = self._load_exemplars()

        # Load the original AI grading result for this student
        original_result = self._find_original_result(student_id)

        if not original_result:
            logger.warning(f"No original result found for {student_id}")
            return

        # For each corrected task, create a new exemplar
        for task_id, new_score in corrected_scores.items():
            # Find original task score
            original_ts = next(
                (
                    ts
                    for ts in original_result.get("task_scores", [])
                    if ts["task_id"] == task_id
                ),
                None,
            )

            if not original_ts:
                continue

            # Only create exemplar if the correction is meaningful
            if abs(original_ts["awarded_points"] - new_score) < 0.5:
                continue

            # Determine quality label based on new score
            max_pts = original_ts["max_points"]
            ratio = new_score / max_pts if max_pts > 0 else 0

            if ratio >= 0.8:
                quality = "EXCELLENT"
            elif ratio >= 0.5:
                quality = "AVERAGE"
            else:
                quality = "POOR"

            # Create exemplar entry
            exemplar_id = f"{task_id}-HITL-{datetime.now().strftime('%Y%m%d%H%M%S')}"

            # Extract submission excerpt from reasoning trace
            submission_excerpt = ""
            if original_result.get("reasoning_trace"):
                for rt in original_result["reasoning_trace"]:
                    if rt["task_id"] == task_id:
                        submission_excerpt = rt.get("pass1_reasoning", "")
                        break

            new_exemplar = {
                "exemplar_id": exemplar_id,
                "submission_excerpt": submission_excerpt[:500],
                "human_grade": new_score,
                "max_points": max_pts,
                "human_feedback": reviewer_notes,
                "calibration_note": (
                    f"HITL correction by {reviewer_id}. "
                    f"AI originally scored {original_ts['awarded_points']}/{max_pts}. "
                    f"Corrected to {new_score}/{max_pts}. "
                    f"Reason: {reviewer_notes}"
                ),
                "source": "hitl_correction",
                "created_at": datetime.now().isoformat(),
            }

            # Add to exemplars
            if task_id not in exemplars.get("exemplars", {}):
                exemplars.setdefault("exemplars", {})[task_id] = []

            exemplars["exemplars"][task_id].append(new_exemplar)
            logger.info(f"New exemplar created: {exemplar_id}")

        # Save updated exemplars
        self._save_exemplars(exemplars)

        # Log the correction
        self._log_correction(student_id, corrected_scores, reviewer_notes, reviewer_id)

    def _load_exemplars(self) -> dict:
        if self.EXEMPLARS_PATH.exists():
            return json.loads(self.EXEMPLARS_PATH.read_text())
        return {"exam_id": "", "exemplars": {}}

    def _save_exemplars(self, exemplars: dict):
        self.EXEMPLARS_PATH.write_text(json.dumps(exemplars, indent=2))

    def _find_original_result(self, student_id: str) -> dict:
        """Find the original AI grading result for a student."""
        results_dir = Path("./results")
        for rfile in results_dir.glob("*.json"):
            if "similarity" in rfile.name:
                continue
            try:
                data = json.loads(rfile.read_text())
                items = data if isinstance(data, list) else [data]
                for item in items:
                    if item.get("student_id") == student_id:
                        return item
            except:
                pass
        return {}

    def _log_correction(self, student_id, corrected_scores, notes, reviewer_id):
        """Append correction to audit log."""
        self.CORRECTIONS_LOG.parent.mkdir(parents=True, exist_ok=True)

        corrections = []
        if self.CORRECTIONS_LOG.exists():
            try:
                corrections = json.loads(self.CORRECTIONS_LOG.read_text())
            except:
                corrections = []

        corrections.append(
            {
                "student_id": student_id,
                "corrected_scores": corrected_scores,
                "reviewer_notes": notes,
                "reviewer_id": reviewer_id,
                "timestamp": datetime.now().isoformat(),
            }
        )

        self.CORRECTIONS_LOG.write_text(json.dumps(corrections, indent=2))
