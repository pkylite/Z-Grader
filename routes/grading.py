"""
Z.Grader Grading Blueprint
=============================
Handles file uploads and grading pipeline execution.
"""

import json
import logging
import threading
from pathlib import Path
from datetime import datetime

from flask import Blueprint, request, render_template, redirect, url_for, flash
from werkzeug.utils import secure_filename

from routes.helpers import load_rubric

logger = logging.getLogger("zgrader.routes.grading")

grading_bp = Blueprint("grading", __name__)

UPLOAD_FOLDER = Path("./uploads")
RESULTS_FOLDER = Path("./results")

# Global grading state (shared with api blueprint)
grading_jobs = {}


def _grade_submission_async(filepath: Path, job_id: str):
    """Background grading task for a single submission."""
    try:
        from core.orchestrator import GradingOrchestrator
        import openai

        orchestrator = GradingOrchestrator()
        orchestrator.set_llm_client(openai.OpenAI())

        result = orchestrator.grade_student(filepath)

        # Save result
        RESULTS_FOLDER.mkdir(exist_ok=True)
        out_path = RESULTS_FOLDER / f"{job_id}.json"
        out_path.write_text(json.dumps(result, indent=2))

        grading_jobs[job_id]["status"] = "complete"
        grading_jobs[job_id]["progress"] = 100
        grading_jobs[job_id]["result"] = result

    except Exception as e:
        logger.error(f"Grading failed for {job_id}: {e}")
        grading_jobs[job_id]["status"] = "error"
        grading_jobs[job_id]["error"] = str(e)


def _grade_batch_async(filepaths: list, job_id: str):
    """Background grading task for batch submissions."""
    try:
        from core.orchestrator import GradingOrchestrator
        from core.similarity import SimilarityChecker
        import openai

        orchestrator = GradingOrchestrator()
        orchestrator.set_llm_client(openai.OpenAI())

        results = []
        total = len(filepaths)

        for i, filepath in enumerate(filepaths):
            result = orchestrator.grade_student(filepath)
            results.append(result)

            grading_jobs[job_id]["completed"] = i + 1
            grading_jobs[job_id]["progress"] = int(((i + 1) / total) * 100)
            grading_jobs[job_id]["results"] = results

        # Save batch result
        RESULTS_FOLDER.mkdir(exist_ok=True)
        out_path = RESULTS_FOLDER / f"{job_id}.json"
        out_path.write_text(json.dumps(results, indent=2))

        # Run plagiarism check
        try:
            checker = SimilarityChecker()
            similarity_report = checker.check_cohort(results)
            sim_path = RESULTS_FOLDER / f"{job_id}_similarity.json"
            sim_path.write_text(json.dumps(similarity_report, indent=2))
            grading_jobs[job_id]["similarity"] = similarity_report
        except Exception as e:
            logger.warning(f"Similarity check failed: {e}")

        grading_jobs[job_id]["status"] = "complete"

    except Exception as e:
        logger.error(f"Batch grading failed for {job_id}: {e}")
        grading_jobs[job_id]["status"] = "error"
        grading_jobs[job_id]["error"] = str(e)


@grading_bp.route("/", methods=["GET", "POST"])
def grade():
    """Upload student submissions and start grading."""
    if request.method == "POST":
        UPLOAD_FOLDER.mkdir(exist_ok=True)

        # Handle single ZIP upload
        if "student_zip" in request.files:
            file = request.files["student_zip"]
            if file and Path(file.filename).suffix.lower() == ".zip":
                filename = secure_filename(file.filename)
                filepath = UPLOAD_FOLDER / filename
                file.save(filepath)

                # Start grading in background thread
                job_id = filename.replace(".zip", "")
                grading_jobs[job_id] = {
                    "status": "grading",
                    "progress": 0,
                    "result": None,
                    "started": datetime.now().isoformat(),
                }

                thread = threading.Thread(
                    target=_grade_submission_async, args=(filepath, job_id)
                )
                thread.start()

                flash(f"Grading started for {filename}", "info")
                return redirect(url_for("grading.grade_progress", job_id=job_id))
            else:
                flash("Please upload a .zip file.", "error")

        # Handle batch: all ZIPs in uploads folder
        if request.form.get("action") == "batch":
            zips = list(UPLOAD_FOLDER.glob("*.zip"))
            if not zips:
                flash("No ZIP files found in uploads folder.", "warning")
                return redirect(url_for("grading.grade"))

            job_id = f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            grading_jobs[job_id] = {
                "status": "grading",
                "progress": 0,
                "total": len(zips),
                "completed": 0,
                "results": [],
                "started": datetime.now().isoformat(),
            }

            thread = threading.Thread(target=_grade_batch_async, args=(zips, job_id))
            thread.start()

            flash(f"Batch grading started for {len(zips)} submissions.", "info")
            return redirect(url_for("grading.grade_progress", job_id=job_id))

        return redirect(url_for("grading.grade"))

    # GET: show upload form + list of uploaded files
    UPLOAD_FOLDER.mkdir(exist_ok=True)
    uploaded_zips = list(UPLOAD_FOLDER.glob("*.zip"))
    active_jobs = {
        k: v for k, v in grading_jobs.items() if v.get("status") == "grading"
    }

    return render_template(
        "grade.html",
        uploaded_files=uploaded_zips,
        active_jobs=active_jobs,
        job_id=None,
        job=None,
    )


@grading_bp.route("/progress/<job_id>")
def grade_progress(job_id):
    """Show grading progress for a specific job."""
    UPLOAD_FOLDER.mkdir(exist_ok=True)
    job = grading_jobs.get(job_id, {"status": "unknown"})
    uploaded_zips = list(UPLOAD_FOLDER.glob("*.zip"))
    active_jobs = {
        k: v for k, v in grading_jobs.items() if v.get("status") == "grading"
    }

    return render_template(
        "grade.html",
        job_id=job_id,
        job=job,
        uploaded_files=uploaded_zips,
        active_jobs=active_jobs,
    )


@grading_bp.route("/progress/<job_id>/poll")
def grade_progress_poll(job_id):
    """HTMX polling endpoint: returns progress partial."""
    job = grading_jobs.get(job_id, {"status": "unknown"})
    return render_template("partials/grading_progress.html", job_id=job_id, job=job)
