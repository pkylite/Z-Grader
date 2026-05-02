"""
Z.Grader Results Blueprint
============================
Handles viewing, detailing, and exporting grading results.
"""

import json
import logging
from pathlib import Path

from flask import Blueprint, render_template, redirect, url_for, flash, send_file

from routes.helpers import load_rubric, get_all_results, find_student_result

logger = logging.getLogger("zgrader.routes.results")

results_bp = Blueprint("results", __name__)


@results_bp.route("/")
def results():
    """View all grading results."""
    all_results = get_all_results()
    return render_template("results.html", results=all_results)


@results_bp.route("/<student_id>")
def results_detail(student_id):
    """Detailed result view for a single student."""
    result = find_student_result(student_id)

    if not result:
        flash(f"No results found for student {student_id}", "warning")
        return redirect(url_for("results.results"))

    rubric = load_rubric()

    return render_template(
        "results_detail.html",
        result=result,
        rubric=rubric,
    )


@results_bp.route("/export/csv")
def export_csv():
    """Export all results as CSV download."""
    from core.output_formatter import OutputFormatter

    formatter = OutputFormatter()
    all_results = get_all_results()

    if not all_results:
        flash("No results to export.", "warning")
        return redirect(url_for("results.results"))

    results_dir = Path("./results")
    csv_path = results_dir / "export.csv"
    formatter.save_csv(all_results, csv_path)

    return send_file(csv_path, as_attachment=True, download_name="zgrader_results.csv")
