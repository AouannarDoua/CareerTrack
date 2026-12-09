"""Application configuration classes.

Secrets and database credentials are always read from environment
variables (loaded from a local ``.env`` file by python-dotenv).
"""
import os
from datetime import timedelta
from urllib.parse import quote_plus

from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


def build_mysql_uri(database_name: str) -> str:
    """Build a SQLAlchemy URI for MySQL (PyMySQL driver, utf8mb4)."""
    user = quote_plus(os.environ.get("MYSQL_USER", ""))
    password = quote_plus(os.environ.get("MYSQL_PASSWORD", ""))
    host = os.environ.get("MYSQL_HOST", "localhost")
    port = os.environ.get("MYSQL_PORT", "3306")
    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{database_name}?charset=utf8mb4"


class Config:
    """Base configuration shared by every environment."""

    SECRET_KEY = os.environ.get("SECRET_KEY")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}

    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = None

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_DURATION = timedelta(days=14)
    PERMANENT_SESSION_LIFETIME = timedelta(hours=12)

    ITEMS_PER_PAGE = 10
    LOGIN_MAX_ATTEMPTS = int(os.environ.get("LOGIN_MAX_ATTEMPTS", 5))
    LOGIN_LOCKOUT_SECONDS = int(os.environ.get("LOGIN_LOCKOUT_SECONDS", 900))


class DevelopmentConfig(Config):
    """Local development against the MySQL database defined in .env."""

    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or build_mysql_uri(
        os.environ.get("MYSQL_DATABASE", "careertrack")
    )


def _env_flag(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


class ProductionConfig(Config):
    """Container / server deployment (Gunicorn behind Nginx). Debug is always off."""

    DEBUG = False
    TESTING = False
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or build_mysql_uri(
        os.environ.get("MYSQL_DATABASE", "careertrack")
    )
    # Trust X-Forwarded-* headers set by the Nginx reverse proxy (one hop only)
    PROXY_FIX_HOPS = int(os.environ.get("PROXY_FIX_HOPS", 1))
    # Enable once the site is served over HTTPS (e.g. on AWS behind a TLS endpoint)
    SESSION_COOKIE_SECURE = _env_flag("SESSION_COOKIE_SECURE")
    REMEMBER_COOKIE_SECURE = _env_flag("SESSION_COOKIE_SECURE")
    PREFERRED_URL_SCHEME = "https" if _env_flag("SESSION_COOKIE_SECURE") else "http"


class TestingConfig(Config):
    """Automated tests: always a database separate from the main one.

    By default an in-memory SQLite database is used so that tests can run
    without touching MySQL. To run the suite against a dedicated MySQL test
    database, either set TEST_DATABASE_URL (full SQLAlchemy URL) or set
    MYSQL_TEST_DATABASE (the URL is then built from the MYSQL_* variables,
    which is what the Docker test service does).
    """

    TESTING = True
    DEBUG = False
    SECRET_KEY = os.environ.get("TEST_SECRET_KEY", "test-only-secret-key")
    SQLALCHEMY_DATABASE_URI = os.environ.get("TEST_DATABASE_URL") or (
        build_mysql_uri(os.environ["MYSQL_TEST_DATABASE"])
        if os.environ.get("MYSQL_TEST_DATABASE")
        else "sqlite:///:memory:"
    )
    SQLALCHEMY_ENGINE_OPTIONS = {}
    WTF_CSRF_ENABLED = False
    LOGIN_MAX_ATTEMPTS = 5
    LOGIN_LOCKOUT_SECONDS = 900


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
