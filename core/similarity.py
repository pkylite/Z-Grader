"""
Z.Grader Similarity Checker
=============================
Cross-references submissions within a cohort using embedding-based similarity.
Uses OpenAI's text-embedding-3-small for cost-effective comparison.
"""

import json
import logging
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

import openai

logger = logging.getLogger("zgrader.similarity")


@dataclass
class SimilarityPair:
    student_a: str
    student_b: str
    similarity: float  # 0.0 to 1.0
    flagged_tasks: list[str] = field(default_factory=list)
    details: dict = field(default_factory=dict)


class SimilarityChecker:
    """Cross-reference student submissions for similarity (plagiarism detection)."""

    SIMILARITY_THRESHOLD = 0.85  # Flag pairs above this

    def __init__(self, model: str = "text-embedding-3-small"):
        self.client = openai.OpenAI()
        self.model = model

    def check_cohort(self, results: list[dict]) -> dict:
        """Compare all pairs of student submissions in a cohort.

        Returns a report with:
        - similarity_matrix: pairwise similarity scores
        - flagged_pairs: pairs above threshold
        - per_task_analysis: which tasks show highest similarity
        """
        if len(results) < 2:
            return {
                "flagged_pairs": [],
                "message": "Need at least 2 submissions for comparison",
            }

        # Extract submission content per student
        student_contents = {}
        for r in results:
            sid = r.get("student_id", "unknown")
            # Build a text representation of the student's work
            content_parts = []
            for ts in r.get("task_scores", []):
                content_parts.append(f"Task {ts['task_id']}: {ts.get('feedback', '')}")
            student_contents[sid] = " ".join(content_parts)

        # Generate embeddings
        embeddings = {}
        for sid, content in student_contents.items():
            try:
                response = self.client.embeddings.create(
                    model=self.model,
                    input=content[:8000],  # Truncate to API limit
                )
                embeddings[sid] = response.data[0].embedding
            except Exception as e:
                logger.error(f"Embedding failed for {sid}: {e}")

        # Compute pairwise cosine similarity
        student_ids = list(embeddings.keys())
        similarity_matrix = {}
        flagged_pairs = []

        for i in range(len(student_ids)):
            for j in range(i + 1, len(student_ids)):
                sid_a = student_ids[i]
                sid_b = student_ids[j]

                sim = self._cosine_similarity(embeddings[sid_a], embeddings[sid_b])

                similarity_matrix[f"{sid_a}__{sid_b}"] = round(sim, 4)

                if sim >= self.SIMILARITY_THRESHOLD:
                    pair = SimilarityPair(
                        student_a=sid_a,
                        student_b=sid_b,
                        similarity=sim,
                    )

                    # Per-task similarity check
                    flagged_tasks = self._check_per_task_similarity(
                        results, sid_a, sid_b
                    )
                    pair.flagged_tasks = flagged_tasks
                    flagged_pairs.append(pair.__dict__)

        # Sort flagged pairs by similarity (highest first)
        flagged_pairs.sort(key=lambda p: p["similarity"], reverse=True)

        return {
            "total_students": len(student_ids),
            "total_pairs_compared": len(similarity_matrix),
            "similarity_threshold": self.SIMILARITY_THRESHOLD,
            "flagged_pairs": flagged_pairs,
            "similarity_matrix": similarity_matrix,
            "summary": {
                "high_risk": len([p for p in flagged_pairs if p["similarity"] >= 0.95]),
                "medium_risk": len(
                    [p for p in flagged_pairs if 0.85 <= p["similarity"] < 0.95]
                ),
            },
        }

    def _check_per_task_similarity(
        self, results: list[dict], sid_a: str, sid_b: str
    ) -> list[str]:
        """Check which specific tasks have unusually similar scores and feedback."""
        result_a = next((r for r in results if r.get("student_id") == sid_a), {})
        result_b = next((r for r in results if r.get("student_id") == sid_b), {})

        flagged = []

        scores_a = {ts["task_id"]: ts for ts in result_a.get("task_scores", [])}
        scores_b = {ts["task_id"]: ts for ts in result_b.get("task_scores", [])}

        for tid in scores_a:
            if tid in scores_b:
                # Same exact score with same confidence is suspicious
                if scores_a[tid]["awarded_points"] == scores_b[tid][
                    "awarded_points"
                ] and scores_a[tid].get("confidence", 0) == scores_b[tid].get(
                    "confidence", 0
                ):
                    flagged.append(tid)

        return flagged

    def _cosine_similarity(self, vec_a: list[float], vec_b: list[float]) -> float:
        """Compute cosine similarity between two vectors."""
        dot = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = sum(a * a for a in vec_a) ** 0.5
        norm_b = sum(b * b for b in vec_b) ** 0.5

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot / (norm_a * norm_b)
