"""
Z.Grader Confidence Analyzer
=============================
Determines when a grading result needs human review.
"""

import logging
from dataclasses import dataclass

logger = logging.getLogger("zgrader.confidence")


@dataclass
class HITLFlag:
    student_id: str
    task_id: str
    reason: str
    severity: str  # LOW, MEDIUM, HIGH, CRITICAL
    auto_action: str  # "queue", "block", "notify"


class ConfidenceAnalyzer:
    """Post-grading confidence analysis and HITL flagging."""

    SEVERITY_THRESHOLDS = {
        "injection_suspected": "CRITICAL",
        "low_confidence": "MEDIUM",
        "pass2_discrepancy": "HIGH",
        "naming_pattern_unknown": "LOW",
        "parse_errors": "MEDIUM",
    }

    def analyze(self, grading_result) -> list[HITLFlag]:
        """Analyze a grading result and return flags for human review."""
        flags = []

        # Injection suspicion
        if grading_result.injection_suspected:
            flags.append(
                HITLFlag(
                    student_id=grading_result.student_id,
                    task_id="ALL",
                    reason="Prompt injection suspected in student submission",
                    severity="CRITICAL",
                    auto_action="block",
                )
            )

        # Low confidence tasks
        for ts in grading_result.task_scores:
            if ts.confidence < 0.5:
                flags.append(
                    HITLFlag(
                        student_id=grading_result.student_id,
                        task_id=ts.task_id,
                        reason=f"Very low grading confidence ({ts.confidence:.2f}): {ts.hitl_reason}",
                        severity="HIGH",
                        auto_action="queue",
                    )
                )
            elif ts.confidence < 0.7:
                flags.append(
                    HITLFlag(
                        student_id=grading_result.student_id,
                        task_id=ts.task_id,
                        reason=f"Moderate grading confidence ({ts.confidence:.2f}): {ts.hitl_reason}",
                        severity="MEDIUM",
                        auto_action="queue",
                    )
                )

        # Pass 2 discrepancies
        for ts in grading_result.task_scores:
            for cs in ts.criteria_scores:
                if abs(cs.pass2_adjustment) >= 3:
                    flags.append(
                        HITLFlag(
                            student_id=grading_result.student_id,
                            task_id=ts.task_id,
                            reason=f"Large Pass 2 adjustment ({cs.pass2_adjustment:+.1f}) on {cs.criterion_id}",
                            severity="HIGH",
                            auto_action="queue",
                        )
                    )

        return flags
