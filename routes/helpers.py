"""
Shared helpers for route blueprints.
"""

import json
import yaml
from pathlib import Path


def load_rubric():
    path = Path("config/rubric_schema.json")
    if path.exists():
        return json.loads(path.read_text())
    return {}


def load_settings():
    path = Path("config/settings.yaml")
    if path.exists():
        return yaml.safe_load(path.read_text()).get("zgrader", {})
    return {}


def get_all_results():
    """Collect all grading results from the results directory."""
    results_dir = Path("./results")
    all_results = []

    for rfile in sorted(
        results_dir.glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True
    ):
        if "similarity" in rfile.name or "benchmark" in rfile.name:
            continue
        try:
            data = json.loads(rfile.read_text())
            if isinstance(data, list):
                for item in data:
                    item["_source"] = rfile.name
                    all_results.append(item)
            else:
                data["_source"] = rfile.name
                all_results.append(data)
        except Exception:
            pass

    all_results.sort(key=lambda x: x.get("percentage", 0), reverse=True)
    return all_results


def find_student_result(student_id):
    """Find the grading result for a specific student."""
    results_dir = Path("./results")
    for rfile in results_dir.glob("*.json"):
        if "similarity" in rfile.name or "benchmark" in rfile.name:
            continue
        try:
            data = json.loads(rfile.read_text())
            items = data if isinstance(data, list) else [data]
            for item in items:
                if item.get("student_id") == student_id:
                    return item
        except Exception:
            pass
    return None
