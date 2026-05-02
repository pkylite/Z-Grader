"""
Z.Grader Database
==================
SQLAlchemy models for persistent storage.
Supports SQLite (single server) and PostgreSQL (production).
"""

import json
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Exam(db.Model):
    """An exam configuration (rubric + solutions)."""

    __tablename__ = "exams"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    exam_id = db.Column(db.String(100), unique=True, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    level = db.Column(db.String(20), default="Masters")  # Bachelors, Masters, PhD
    total_marks = db.Column(db.Integer, default=100)
    rubric_json = db.Column(db.Text, nullable=False)  # Full rubric JSON
    solutions_json = db.Column(db.Text, default="{}")
    exemplars_json = db.Column(db.Text, default='{"exemplars": {}}')
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    grading_results = db.relationship("GradingResult", backref="exam", lazy="dynamic")

    @property
    def rubric(self):
        return json.loads(self.rubric_json)

    @rubric.setter
    def rubric(self, value):
        self.rubric_json = json.dumps(value)

    @property
    def solutions(self):
        return json.loads(self.solutions_json)

    @solutions.setter
    def solutions(self, value):
        self.solutions_json = json.dumps(value)

    @property
    def exemplars(self):
        return json.loads(self.exemplars_json)

    @exemplars.setter
    def exemplars(self, value):
        self.exemplars_json = json.dumps(value)


class GradingResult(db.Model):
    """A single student's grading result."""

    __tablename__ = "grading_results"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    exam_id = db.Column(db.String(36), db.ForeignKey("exams.id"), nullable=False)
    student_id = db.Column(db.String(100), nullable=False, index=True)
    total_marks = db.Column(db.Float, default=0.0)
    percentage = db.Column(db.Float, default=0.0)
    task_scores_json = db.Column(db.Text, default="[]")
    overall_feedback = db.Column(db.Text, default="")
    processing_errors_json = db.Column(db.Text, default="[]")
    sanitization_log_json = db.Column(db.Text, default="[]")
    reasoning_trace_json = db.Column(db.Text, default="[]")
    hitl_flagged = db.Column(db.Boolean, default=False, index=True)
    injection_suspected = db.Column(db.Boolean, default=False)

    # Token and cost tracking
    prompt_tokens = db.Column(db.Integer, default=0)
    completion_tokens = db.Column(db.Integer, default=0)
    total_tokens = db.Column(db.Integer, default=0)
    estimated_cost_usd = db.Column(db.Float, default=0.0)
    grading_duration_seconds = db.Column(db.Float, default=0.0)

    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    # Unique constraint: one result per student per exam
    __table_args__ = (
        db.UniqueConstraint("exam_id", "student_id", name="uq_exam_student"),
    )

    @property
    def task_scores(self):
        return json.loads(self.task_scores_json)

    @task_scores.setter
    def task_scores(self, value):
        self.task_scores_json = json.dumps(value)

    @property
    def processing_errors(self):
        return json.loads(self.processing_errors_json)

    @processing_errors.setter
    def processing_errors(self, value):
        self.processing_errors_json = json.dumps(value)

    @property
    def sanitization_log(self):
        return json.loads(self.sanitization_log_json)

    @sanitization_log.setter
    def sanitization_log(self, value):
        self.sanitization_log_json = json.dumps(value)

    @property
    def reasoning_trace(self):
        return json.loads(self.reasoning_trace_json)

    @reasoning_trace.setter
    def reasoning_trace(self, value):
        self.reasoning_trace_json = json.dumps(value)

    def to_dict(self) -> dict:
        """Convert to the standard output JSON format."""
        return {
            "student_id": self.student_id,
            "total_marks": self.total_marks,
            "percentage": self.percentage,
            "task_scores": self.task_scores,
            "overall_feedback": self.overall_feedback,
            "processing_errors": self.processing_errors,
            "hitl_flagged": self.hitl_flagged,
            "injection_suspected": self.injection_suspected,
            "sanitization_log": (
                self.sanitization_log if True else []
            ),  # Toggle for privacy
            "reasoning_trace": self.reasoning_trace if True else [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ReviewItem(db.Model):
    """HITL review queue item."""

    __tablename__ = "review_items"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    grading_result_id = db.Column(
        db.String(36), db.ForeignKey("grading_results.id"), nullable=False
    )
    student_id = db.Column(db.String(100), nullable=False, index=True)
    reason = db.Column(db.Text, nullable=False)
    severity = db.Column(db.String(20), default="MEDIUM")  # LOW, MEDIUM, HIGH, CRITICAL

    reviewed = db.Column(db.Boolean, default=False, index=True)
    reviewer_id = db.Column(db.String(100), default="")
    reviewer_action = db.Column(db.String(20), default="")  # accept, override, regrade
    reviewer_notes = db.Column(db.Text, default="")
    reviewed_at = db.Column(db.DateTime, nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship
    grading_result = db.relationship("GradingResult", backref="review_items")


class AuditLog(db.Model):
    """Immutable audit trail for all grading actions."""

    __tablename__ = "audit_log"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    action = db.Column(
        db.String(50), nullable=False, index=True
    )  # grade, review, export, calibrate
    actor = db.Column(db.String(100), default="system")
    student_id = db.Column(db.String(100), nullable=True)
    exam_id = db.Column(db.String(100), nullable=True)
    details_json = db.Column(db.Text, default="{}")
    ip_address = db.Column(db.String(45), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    @property
    def details(self):
        return json.loads(self.details_json)

    @details.setter
    def details(self, value):
        self.details_json = json.dumps(value, default=str)


def init_db(app, database_url: str = None):
    """Initialize database with the Flask app."""
    db_url = database_url or app.config.get(
        "SQLALCHEMY_DATABASE_URI", "sqlite:///zgrader.db"
    )
    app.config["SQLALCHEMY_DATABASE_URI"] = db_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_pre_ping": True,
        "pool_recycle": 3600,
    }

    db.init_app(app)

    with app.app_context():
        db.create_all()
        logger = __import__("logging").getLogger("zgrader.database")
        logger.info(f"Database initialized: {db_url.split('://')[0]}")

    return db
