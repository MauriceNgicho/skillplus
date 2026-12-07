"""Application configuration.

Environment variables are loaded from the nearest .env file (or the process
environment). See backend/.env.example for the full list.
"""

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

# Load .env when running plain Python scripts (seed.py, pytest, python run.py)
# as well as through the Flask CLI.
load_dotenv()

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CORS_ORIGINS = ["http://localhost:3000"]


def _cors_origins(raw_value):
    """Parse a comma-separated CORS origin list into a clean list."""
    if not raw_value:
        return list(DEFAULT_CORS_ORIGINS)
    origins = [origin.strip() for origin in raw_value.split(",") if origin.strip()]
    return origins or list(DEFAULT_CORS_ORIGINS)


def validate_required_config(config):
    """Fail fast in production if secrets were left at their defaults."""
    weak_values = {"", "dev-secret-key", "jwt-secret-string", None}
    if config.get("SECRET_KEY") in weak_values:
        raise RuntimeError("SECRET_KEY must be set to a strong value in production")
    if config.get("JWT_SECRET_KEY") in weak_values:
        raise RuntimeError("JWT_SECRET_KEY must be set to a strong value in production")


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "postgresql://localhost/skillplus")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "jwt-secret-string")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)
    JWT_ERROR_MESSAGE_KEY = "error"
    JWT_IDENTITY_CLAIM = "sub"
    JWT_DECODE_ALGORITHMS = ["HS256"]

    # Absolute path so uploads behave the same regardless of the working
    # directory used to start the app.
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER") or str(BACKEND_DIR / "uploads")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB

    CORS_ORIGINS = _cors_origins(os.getenv("CORS_ORIGINS"))


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


class TestingConfig(Config):
    TESTING = True
    # TEST_DATABASE_URL is the documented name. TESTDATABASE_URL is accepted
    # as a legacy alias so older local .env files keep working.
    SQLALCHEMY_DATABASE_URI = (
        os.getenv("TEST_DATABASE_URL")
    )
    WTF_CSRF_ENABLED = False
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=5)
    UPLOAD_FOLDER = str(BACKEND_DIR / "uploads")


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}


def get_config(name):
    """Return the config class for the given name."""
    return CONFIG_MAP.get(name.lower(), DevelopmentConfig)
