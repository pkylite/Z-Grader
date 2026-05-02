"""
Z.Grader Review Blueprint
===========================
Handles the Human-in-the-Loop (HITL) review queue.
"""

import json
import logging
from pathlib import Path

from flask import Blueprint, render_template, redirect, url_for, flash, session

from routes.helpers import load_rubric, find_student_result

logger = logging.getLogger("zgrader.routes.review")

review_bp = Blueprint("review", __name__)


def _get_queue():
    """Lazy-load the review queue."""
    from hitl.review_queue import ReviewQueue

    return ReviewQueue()


@review_bp.route("/")
def review_queue():
    """Human-in-the-loop review queue."""
    queue = _get_queue()
    pending = queue.get_pending()
    return render_template("review_queue.html", pending_reviews=pending)


@review_bp.route("/<student_id>", methods=["GET", "POST"])
def review_action(student_id):
    """Review a single flagged student result."""
    queue = _get_queue()

    if request.method == "POST":
        # We need to import request here since it's used in POST
        from flask import request

        action = request.form.get("action")  # accept, override, regrade
        notes = request.form.get("notes", "")
        reviewer_id = session.get("user_id", "anonymous")

        # If override, save corrected scores as new exemplar
        if action == "override":
            corrected_scores = {}
            for key, value in request.form.items():
                if key.startswith("score_"):
                    task_id = key.replace("score_", "")
                    try:
                        corrected_scores[task_id] = float(value)
                    except ValueError:
                        pass

            # Feed corrections back as new exemplars
            if corrected_scores:
                try:
                    from core.feedback_loop import FeedbackLoop

                    loop = FeedbackLoop()
                    loop.save_correction(
                        student_id, corrected_scores, notes, reviewer_id
                    )
                except Exception as e:
                    logger.error(f"Failed to save correction: {e}")

        queue.mark_reviewed(student_id, reviewer_id, action, notes)
        flash(f"Review submitted for {student_id}: {action}", "success")
        return redirect(url_for("review.review_queue"))

    # GET: show review form
    pending = queue.get_pending()
    item = next((i for i in pending if i["student_id"] == student_id), None)

    if not item:
        flash("Item not found in review queue.", "warning")
        return redirect(url_for("review.review_queue"))

    rubric = load_rubric()

    return render_template(
        "review_action.html",
        review_item=item,
        rubric=rubric,
    )
