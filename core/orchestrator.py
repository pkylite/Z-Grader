"""
Z.Grader Orchestrator
=====================
Main pipeline that coordinates all components.
"""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .sanitizer import InputSanitizer
from .file_parser import FileParser
from .grading_engine import GradingEngine, GradingResult
from .confidence import ConfidenceAnalyzer
from .output_formatter import OutputFormatter
from ..utils.student_id_extractor import StudentIDExtractor

logger = logging.getLogger("zgrader.orchestrator")


class GradingOrchestrator:
    def __init__(self, config_path: str = "config/settings.yaml"):
        import yaml

        with open(config_path) as f:
            self.config = yaml.safe_load(f)["zgrader"]

        self.sanitizer = InputSanitizer(config_path)
        self.parser = FileParser(self.config)
        self.id_extractor = StudentIDExtractor()
        self.formatter = OutputFormatter(self.config)

        # LLM client will be injected
        self.grading_engine: Optional[GradingEngine] = None

    def set_llm_client(self, client):
        """Inject the LLM client (OpenAI-compatible)."""
        self.grading_engine = GradingEngine(
            llm_client=client,
            config_path="config/settings.yaml",
        )

    def grade_student(self, submission_path: Path) -> dict:
        """Grade a single student submission.

        Args:
            submission_path: Path to student's ZIP file or folder.

        Returns:
            JSON-serializable grading result.
        """
        logger.info(f"Processing: {submission_path}")

        # ====== STEP 1: Identify Student ======
        identity = self.id_extractor.extract(submission_path)
        logger.info(
            f"Student ID: {identity.student_id} "
            f"(confidence: {identity.confidence}, "
            f"pattern: {identity.naming_pattern_used})"
        )

        processing_errors = []
        if identity.confidence < 0.5:
            processing_errors.append(
                f"Low confidence student ID extraction: {identity.student_id} "
                f"(pattern: {identity.naming_pattern_used})"
            )

        # ====== STEP 2: Extract Files ======
        if submission_path.suffix.lower() == ".zip":
            import tempfile

            extract_dir = Path(tempfile.mkdtemp(prefix="zgrader_"))
            files = self.parser.extract_zip(submission_path, extract_dir)
        elif submission_path.is_dir():
            files = list(submission_path.rglob("*"))
            files = [f for f in files if f.is_file()]
        else:
            files = [submission_path]

        # ====== STEP 3: Parse Files ======
        parsed_files = []
        for f in files:
            # Skip hidden files and macOS metadata
            if f.name.startswith(".") or "__MACOSX" in str(f):
                continue
            pf = self.parser.parse_file(f)
            parsed_files.append(pf)
            if pf.parse_errors:
                processing_errors.extend(f"{pf.filename}: {e}" for e in pf.parse_errors)

        # ====== STEP 4: Sanitize All Inputs ======
        sanitization_results = []
        for pf in parsed_files:
            if pf.content_type in ("text", "code", "pcap_summary", "pdf_text"):
                sr = self.sanitizer.sanitize(pf.content, file_context=pf.filename)
                sanitization_results.append(sr)
                # Replace content with sanitized version
                pf.content = sr.sanitized_text

        # ====== STEP 5: Grade ======
        if not self.grading_engine:
            raise RuntimeError("LLM client not set. Call set_llm_client() first.")

        result = self.grading_engine.grade_submission(
            student_id=identity.student_id,
            parsed_files=parsed_files,
            sanitization_results=sanitization_results,
        )

        # ====== STEP 6: Post-Processing ======
        result.processing_errors.extend(processing_errors)

        # ====== STEP 7: Format Output ======
        output = self.formatter.format(result)

        # ====== STEP 8: Queue for HITL if flagged ======
        if result.hitl_flagged and self.config["hitl"]["enabled"]:
            self._queue_for_hitl_review(result, submission_path)

        return output

    def grade_batch(self, submissions_dir: Path) -> list[dict]:
        """Grade all student submissions in a directory."""
        results = []

        # Find all ZIP files and student folders
        submissions = list(submissions_dir.glob("*.zip"))
        submissions += [
            d
            for d in submissions_dir.iterdir()
            if d.is_dir() and not d.name.startswith(".")
        ]

        logger.info(f"Found {len(submissions)} submissions to grade")

        for i, sub_path in enumerate(submissions, 1):
            logger.info(f"Grading [{i}/{len(submissions)}]: {sub_path.name}")
            try:
                result = self.grade_student(sub_path)
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to grade {sub_path.name}: {e}")
                results.append(
                    {
                        "student_id": sub_path.stem,
                        "total_marks": 0,
                        "percentage": 0,
                        "task_scores": [],
                        "overall_feedback": f"Grading failed: {str(e)}",
                        "processing_errors": [str(e)],
                    }
                )

        # Batch summary
        if results:
            avg_pct = sum(r.get("percentage", 0) for r in results) / len(results)
            flagged = sum(1 for r in results if r.get("hitl_flagged", False))
            logger.info(
                f"Batch complete: {len(results)} graded, "
                f"avg {avg_pct:.1f}%, {flagged} flagged for review"
            )

        return results

    def _queue_for_hitl_review(self, result: GradingResult, path: Path):
        """Add flagged result to human review queue."""
        from ..hitl.review_queue import ReviewQueue

        queue = ReviewQueue()
        queue.add(result, path)
        logger.info(f"Queued {result.student_id} for HITL review")


def _walk_path(path):
    """Compatibility."""
    import os

    for root, dirs, files in os.walk(str(path)):
        yield root, dirs, files
