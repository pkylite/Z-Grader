"""
Z.Grader — Flask Application Factory
======================================
Production-ready with database, CSRF, session management, and audit logging.
"""

import os
import logging
from pathlib import Path

from flask import Flask, app, g, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_talisman import Talisman

from core.config import get_config
from core.database import db, init_db, AuditLog

logger = logging.getLogger("zgrader.app")


def create_app(config_override=None):
    """Application factory for production deployment."""

    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )

    # ─── Load Configuration ───
    config = get_config()
    if config_override:
        for key, value in config_override.items():
            app.config[key] = value

    app.config["SECRET_KEY"] = config.secret_key
    app.config["MAX_CONTENT_LENGTH"] = config.max_upload_mb * 1024 * 1024
    app.config["PERMANENT_SESSION_LIFETIME"] = 3600 * config.session_timeout_hours
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    if config.env == "production":
        app.config["SESSION_COOKIE_SECURE"] = True
        app.config["REMEMBER_COOKIE_SECURE"] = True

    # ─── Initialize Database ───
    init_db(app, config.database_url)

    # ─── Security Headers (Talisman) ───
    if config.env == "production":
        Talisman(app, force_https=True, strict_transport_security=True)

    # ─── Rate Limiting ───
    limiter = Limiter(
        app=app,
        key_func=get_remote_address,
        default_limits=["200 per day", "50 per hour"],
        storage_uri="memory://",  # Use "redis://localhost:6379" in production
    )

    # ─── Create Directories ───
    for d in ["uploads", "results", "logs", "hitl", "config"]:
        Path(d).mkdir(parents=True, exist_ok=True)

    # ─── Register Blueprints ───
    from routes.main import main_bp
    from routes.grading import grading_bp, grading_jobs as grading_bp_jobs
    from routes.results import results_bp
    from routes.review import review_bp
    from routes.api import api_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(grading_bp, url_prefix="/grade")
    app.register_blueprint(results_bp, url_prefix="/results")
    app.register_blueprint(review_bp, url_prefix="/review")
    app.register_blueprint(api_bp, url_prefix="/api")

    api_bp.grading_jobs = grading_bp_jobs

    # ─── Context Processor ───
    @app.context_processor
    def inject_globals():
        try:
            count = ReviewItem.query.filter_by(reviewed=False).count()
        except Exception:
            count = 0
        return {"pending_reviews": count}

    # ─── Request Hooks (Audit Logging) ───
    @app.before_request
    def before_request():
        g.request_start = __import__("time").time()

    @app.after_request
    def after_request(response):
        # Log all requests in production
        if config.env == "production":
            duration = __import__("time").time() - getattr(g, "request_start", 0)
            if request.path not in ("/health", "/favicon.ico"):
                try:
                    audit = AuditLog(
                        action="http_request",
                        actor=g.get("user_id", "anonymous"),
                        details={
                            "method": request.method,
                            "path": request.path,
                            "status": response.status_code,
                            "duration_ms": round(duration * 1000, 1),
                        },
                        ip_address=request.remote_addr,
                    )
                    db.session.add(audit)
                    db.session.commit()
                except Exception:
                    pass  # Don't fail the request over audit logging

        # Security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        return response

    # ─── Error Handlers ───
    @app.errorhandler(404)
    def not_found(e):
        if request.path.startswith("/api/"):
            return {"error": "Not found"}, 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(e):
        logger.error(f"Internal error: {e}")
        if request.path.startswith("/api/"):
            return {"error": "Internal server error"}, 500
        return render_template("errors/500.html"), 500

    @app.errorhandler(413)
    def file_too_large(e):
        if request.path.startswith("/api/"):
            return {"error": f"File too large. Max {config.max_upload_mb}MB"}, 413
        return render_template("errors/413.html", max_mb=config.max_upload_mb), 413

    logger.info(f"Z.Grader initialized in {config.env} mode")
    return app


# For development: python app.py
if __name__ == "__main__":
    app = create_app()
    config = get_config()
    app.run(
        host=config.host,
        port=config.port,
        debug=(config.env == "development"),
    )
