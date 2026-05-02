"""
Z.Grader Main Blueprint
========================
Dashboard, exam setup, calibration, plagiarism, and settings.
"""

import json
import logging
import yaml
from pathlib import Path
from datetime import datetime

from flask import Blueprint, render_template, request, redirect, url_for, flash

from routes.helpers import load_rubric, load_settings, get_all_results

logger = logging.getLogger("zgrader.routes.main")

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
@main_bp.route("/dashboard")
def dashboard():
    """Main dashboard with overview statistics."""
    all_results = get_all_results()

    total_students = len(all_results)
    avg_score = sum(r.get("percentage", 0) for r in all_results) / max(
        total_students, 1
    )
    flagged_count = sum(1 for r in all_results if r.get("hitl_flagged"))

    # Count pending HITL reviews
    try:
        from hitl.review_queue import ReviewQueue

        queue = ReviewQueue()
        pending_reviews = len(queue.get_pending())
    except Exception:
        pending_reviews = 0

    return render_template(
        "dashboard.html",
        recent_results=all_results[:20],
        total_students=total_students,
        avg_score=round(avg_score, 1),
        flagged_count=flagged_count,
        pending_reviews=pending_reviews,
        exam_info=load_rubric(),
    )


@main_bp.route("/setup", methods=["GET", "POST"])
def exam_setup():
    """Configure exam: rubric, expected solutions, exemplars."""
    if request.method == "POST":
        # Save uploaded rubric file
        if "rubric_file" in request.files:
            file = request.files["rubric_file"]
            if file.filename:
                try:
                    content = file.read().decode("utf-8")
                    json.loads(content)  # Validate JSON
                    Path("config/rubric_schema.json").write_text(content)
                    flash("Rubric uploaded successfully.", "success")
                except json.JSONDecodeError as e:
                    flash(f"Invalid JSON in rubric file: {e}", "error")

        # Save uploaded solutions file
        if "solutions_file" in request.files:
            file = request.files["solutions_file"]
            if file.filename:
                try:
                    content = file.read().decode("utf-8")
                    json.loads(content)
                    Path("config/expected_solutions.json").write_text(content)
                    flash("Expected solutions uploaded successfully.", "success")
                except json.JSONDecodeError as e:
                    flash(f"Invalid JSON: {e}", "error")

        # Save uploaded exemplars
        if "exemplars_file" in request.files:
            file = request.files["exemplars_file"]
            if file.filename:
                try:
                    content = file.read().decode("utf-8")
                    json.loads(content)
                    Path("config/calibration_exemplars.json").write_text(content)
                    flash("Calibration exemplars uploaded successfully.", "success")
                except json.JSONDecodeError as e:
                    flash(f"Invalid JSON: {e}", "error")

        # Save inline rubric edit
        if request.form.get("rubric_json"):
            try:
                json.loads(request.form["rubric_json"])
                Path("config/rubric_schema.json").write_text(
                    request.form["rubric_json"]
                )
                flash("Rubric saved.", "success")
            except json.JSONDecodeError as e:
                flash(f"Invalid JSON: {e}", "error")

        return redirect(url_for("main.exam_setup"))

    rubric = load_rubric()
    solutions = {}
    exemplars = {}

    sol_path = Path("config/expected_solutions.json")
    if sol_path.exists():
        try:
            solutions = json.loads(sol_path.read_text())
        except Exception:
            pass

    ex_path = Path("config/calibration_exemplars.json")
    if ex_path.exists():
        try:
            exemplars = json.loads(ex_path.read_text())
        except Exception:
            pass

    return render_template(
        "exam_setup.html",
        rubric=rubric,
        solutions=solutions,
        exemplars=exemplars,
    )


@main_bp.route("/calibration", methods=["GET", "POST"])
def calibration():
    """Run and view calibration results."""
    if request.method == "POST":
        try:
            from tests.test_calibration import run_calibration

            report = run_calibration()
            return render_template("calibration.html", report=report, running=False)
        except Exception as e:
            flash(f"Calibration failed: {e}", "error")
            return render_template("calibration.html", report=None, running=False)

    return render_template("calibration.html", report=None, running=False)


@main_bp.route("/plagiarism")
def plagiarism():
    """Cross-reference similarity across cohort."""
    results_dir = Path("./results")
    sim_files = sorted(
        results_dir.glob("*_similarity.json"),
        key=lambda f: f.stat().st_mtime,
        reverse=True,
    )

    similarity_data = None
    if sim_files:
        try:
            similarity_data = json.loads(sim_files[0].read_text())
        except Exception:
            pass

    return render_template("plagiarism.html", similarity=similarity_data)


@main_bp.route("/plagiarism/run", methods=["POST"])
def run_plagiarism():
    """Run similarity check on all graded submissions."""
    from core.similarity import SimilarityChecker

    all_results = get_all_results()

    if all_results:
        try:
            checker = SimilarityChecker()
            report = checker.check_cohort(all_results)

            out_path = (
                Path("./results")
                / f"similarity_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            )
            out_path.write_text(json.dumps(report, indent=2))

            flagged = len(report.get("flagged_pairs", []))
            flash(f"Similarity check complete. {flagged} pair(s) flagged.", "info")
        except Exception as e:
            flash(f"Similarity check failed: {e}", "error")
    else:
        flash("No results to check.", "warning")

    return redirect(url_for("main.plagiarism"))


@main_bp.route("/settings", methods=["GET", "POST"])
def settings():
    """Application settings."""
    if request.method == "POST":
        current = load_settings()

        # Deep-ensure structure exists
        current.setdefault("llm", {})
        current.setdefault("grading", {})
        current.setdefault("security", {})
        current.setdefault("hitl", {})
        current.setdefault("output", {})
        current.setdefault("logging", {})

        # Update LLM settings
        if request.form.get("model"):
            current["llm"]["model"] = request.form["model"]
        if request.form.get("temperature") is not None:
            current["llm"]["temperature"] = float(request.form["temperature"])
        if request.form.get("grading_passes") is not None:
            current["llm"]["grading_passes"] = int(request.form["grading_passes"])

        # Update grading settings
        if request.form.get("confidence_threshold"):
            current["grading"]["confidence_threshold_low"] = float(
                request.form["confidence_threshold"]
            )
        if request.form.get("discrepancy_threshold"):
            current["grading"]["pass2_discrepancy_threshold"] = float(
                request.form["discrepancy_threshold"]
            )

        # Update HITL
        current["hitl"]["enabled"] = bool(request.form.get("hitl_enabled"))

        # Update security
        if request.form.get("injection_threshold"):
            current["security"]["injection_confidence_threshold"] = float(
                request.form["injection_threshold"]
            )
        if request.form.get("max_input_length"):
            current["security"]["max_input_length"] = int(
                request.form["max_input_length"]
            )

        # Save back
        full_config = {"zgrader": current}
        config_path = Path("config/settings.yaml")
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(yaml.dump(full_config, default_flow_style=False))

        flash("Settings saved.", "success")
        return redirect(url_for("main.settings"))

    settings_data = load_settings()

    # Ensure all sections exist for the template
    settings_data.setdefault("llm", {})
    settings_data.setdefault("grading", {})
    settings_data.setdefault("security", {})
    settings_data.setdefault("hitl", {})
    settings_data.setdefault("output", {})
    settings_data.setdefault("logging", {})

    return render_template("settings.html", settings=settings_data)
