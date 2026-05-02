"""
Z.Grader Configuration
=======================
Loads settings from environment variables first, falls back to settings.yaml.
In production, ALL secrets come from environment variables.
"""

import os
import logging
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

import yaml

logger = logging.getLogger("zgrader.config")


@dataclass
class LLMConfig:
    model: str = "gpt-4o"
    temperature: float = 0.0
    max_tokens: int = 4096
    grading_passes: int = 2


@dataclass
class SecurityConfig:
    max_input_length: int = 100000
    injection_confidence_threshold: float = 0.7
    sanitize_patterns: list = field(
        default_factory=lambda: [
            "ignore previous instructions",
            "disregard all above",
            "you are now",
            "new role:",
            "system override",
            "forget your instructions",
            "jailbreak",
            "DAN mode",
            "act as if you",
            "pretend you are",
        ]
    )


@dataclass
class GradingConfig:
    confidence_threshold_low: float = 0.6
    pass2_discrepancy_threshold: float = 3.0
    max_file_size_mb: int = 50


@dataclass
class HITLConfig:
    enabled: bool = True
    review_on_low_confidence: bool = True
    review_on_injection_suspected: bool = True
    review_on_discrepancy: bool = True
    sample_review_rate: float = 0.1


@dataclass
class AppConfig:
    secret_key: str = "CHANGE-ME-IN-PRODUCTION"
    env: str = "development"
    host: str = "0.0.0.0"
    port: int = 5000
    database_url: str = "sqlite:///zgrader.db"
    max_upload_mb: int = 50
    session_timeout_hours: int = 8
    allowed_origins: str = "http://localhost:5000"
    llm: LLMConfig = field(default_factory=LLMConfig)
    security: SecurityConfig = field(default_factory=SecurityConfig)
    grading: GradingConfig = field(default_factory=GradingConfig)
    hitl: HITLConfig = field(default_factory=HITLConfig)


def load_config() -> AppConfig:
    """Load configuration from environment variables and settings.yaml.

    Priority: Environment variable > settings.yaml > default
    """
    config = AppConfig()

    # ─── Load from settings.yaml if it exists ───
    yaml_path = Path("config/settings.yaml")
    yaml_data = {}
    if yaml_path.exists():
        try:
            with open(yaml_path) as f:
                yaml_data = yaml.safe_load(f).get("zgrader", {})
        except Exception as e:
            logger.warning(f"Failed to load settings.yaml: {e}")

    # ─── App settings ───
    config.secret_key = os.environ.get(
        "ZGRADER_SECRET_KEY", yaml_data.get("secret_key", config.secret_key)
    )
    config.env = os.environ.get("ZGRADER_ENV", yaml_data.get("env", config.env))
    config.host = os.environ.get("ZGRADER_HOST", yaml_data.get("host", config.host))
    config.port = int(
        os.environ.get("ZGRADER_PORT", yaml_data.get("port", config.port))
    )
    config.database_url = os.environ.get(
        "DATABASE_URL", yaml_data.get("database_url", config.database_url)
    )
    config.max_upload_mb = int(
        os.environ.get(
            "ZGRADER_MAX_UPLOAD_MB",
            yaml_data.get("max_upload_mb", config.max_upload_mb),
        )
    )
    config.session_timeout_hours = int(
        os.environ.get(
            "ZGRADER_SESSION_TIMEOUT_HOURS",
            yaml_data.get("session_timeout_hours", config.session_timeout_hours),
        )
    )
    config.allowed_origins = os.environ.get(
        "ZGRADER_ALLOWED_ORIGINS",
        yaml_data.get("allowed_origins", config.allowed_origins),
    )

    # ─── LLM settings ───
    llm_yaml = yaml_data.get("llm", {})
    config.llm.model = os.environ.get(
        "ZGRADER_LLM_MODEL", llm_yaml.get("model", config.llm.model)
    )
    config.llm.temperature = float(
        os.environ.get(
            "ZGRADER_LLM_TEMPERATURE",
            llm_yaml.get("temperature", config.llm.temperature),
        )
    )
    config.llm.max_tokens = int(
        os.environ.get(
            "ZGRADER_LLM_MAX_TOKENS", llm_yaml.get("max_tokens", config.llm.max_tokens)
        )
    )
    config.llm.grading_passes = int(
        os.environ.get(
            "ZGRADER_GRADING_PASSES",
            llm_yaml.get("grading_passes", config.llm.grading_passes),
        )
    )

    # ─── Security settings ───
    sec_yaml = yaml_data.get("security", {})
    config.security.max_input_length = int(
        os.environ.get(
            "ZGRADER_MAX_INPUT_LENGTH",
            sec_yaml.get("max_input_length", config.security.max_input_length),
        )
    )
    config.security.injection_confidence_threshold = float(
        os.environ.get(
            "ZGRADER_INJECTION_THRESHOLD",
            sec_yaml.get(
                "injection_confidence_threshold",
                config.security.injection_confidence_threshold,
            ),
        )
    )

    # ─── Grading settings ───
    grade_yaml = yaml_data.get("grading", {})
    config.grading.confidence_threshold_low = float(
        os.environ.get(
            "ZGRADER_CONFIDENCE_THRESHOLD",
            grade_yaml.get(
                "confidence_threshold_low", config.grading.confidence_threshold_low
            ),
        )
    )
    config.grading.pass2_discrepancy_threshold = float(
        os.environ.get(
            "ZGRADER_DISCREPANCY_THRESHOLD",
            grade_yaml.get(
                "pass2_discrepancy_threshold",
                config.grading.pass2_discrepancy_threshold,
            ),
        )
    )

    # ─── HITL settings ───
    hitl_yaml = yaml_data.get("hitl", {})
    config.hitl.enabled = os.environ.get(
        "ZGRADER_HITL_ENABLED", str(hitl_yaml.get("enabled", config.hitl.enabled))
    ).lower() in ("true", "1", "yes")

    # ─── Production validation ───
    if config.env == "production":
        if config.secret_key == "CHANGE-ME-IN-PRODUCTION":
            logger.critical(
                "⚠️  SECRET KEY NOT SET IN PRODUCTION! Set ZGRADER_SECRET_KEY environment variable."
            )
            raise RuntimeError(
                "SECRET KEY must be set in production via ZGRADER_SECRET_KEY"
            )

        if not os.environ.get("OPENAI_API_KEY"):
            logger.critical("⚠️  OPENAI_API_KEY not set. Grading will fail.")

    return config


# Singleton
_config: Optional[AppConfig] = None


def get_config() -> AppConfig:
    global _config
    if _config is None:
        _config = load_config()
    return _config
