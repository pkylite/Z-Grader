"""
Z.Grader API Blueprint
========================
HTMX polling endpoints and internal API routes.
"""

import json
import logging
from pathlib import Path

from flask import Blueprint, render_template, jsonify

logger = logging.getLogger("zgrader.routes.api")

api_bp = Blueprint("api", __name__)

# Reference to the global grading jobs dict from app.py
# This will be set by app.py during blueprint registration
grading_jobs = {}


@api_bp.route("/grade-progress/<job_id>/poll")
def grade_progress_poll(job_id):
    """HTMX polling endpoint: returns progress partial."""
    job = grading_jobs.get(job_id, {"status": "unknown"})
    return render_template("partials/grading_progress.html", job_id=job_id, job=job)


@api_bp.route("/health")
def health():
    """Health check endpoint for monitoring and Docker."""
    return jsonify({"status": "healthy", "version": "1.0.0"})
