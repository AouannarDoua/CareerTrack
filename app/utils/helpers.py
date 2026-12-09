"""Generic helpers used across blueprints and services."""
import threading
import time
from datetime import date, datetime
from urllib.parse import urljoin, urlparse

from flask import abort, request

FRENCH_MONTHS = [
    "janv.", "févr.", "mars", "avr.", "mai", "juin",
    "juil.", "août", "sept.", "oct.", "nov.", "déc.",
]


def local_now() -> datetime:
    """Naive local datetime (the application runs locally on one machine)."""
    return datetime.now().replace(microsecond=0)


def local_today() -> date:
    return local_now().date()


def initials_from(text: str) -> str:
    parts = [p for p in (text or "").replace("-", " ").split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[1][0]).upper()


def get_owned_or_404(model, object_id, user):
    """Return an object only if it belongs to ``user`` (prevents IDOR).

    A 404 is returned for objects owned by other users so that their
    existence is not disclosed.
    """
    from app.extensions import db

    obj = db.session.execute(
        db.select(model).filter_by(id=object_id, user_id=user.id)
    ).scalar_one_or_none()
    if obj is None:
        abort(404)
    return obj


def is_safe_redirect_url(target: str) -> bool:
    """Only allow redirects to the same host (prevents open redirects)."""
    if not target:
        return False
    host_url = urlparse(request.host_url)
    redirect_url = urlparse(urljoin(request.host_url, target))
    return redirect_url.scheme in ("http", "https") and host_url.netloc == redirect_url.netloc


def parse_iso_date(value):
    """Parse YYYY-MM-DD, return None when invalid or empty."""
    if not value:
        return None
    try:
        return datetime.strptime(value[:10], "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def format_date_fr(value, with_time=False) -> str:
    if not value:
        return "—"
    text = f"{value.day:02d} {FRENCH_MONTHS[value.month - 1]} {value.year}"
    if with_time and isinstance(value, datetime):
        text += f" à {value.hour:02d}:{value.minute:02d}"
    return text


def month_label_fr(year: int, month: int) -> str:
    return f"{FRENCH_MONTHS[month - 1].capitalize()} {str(year)[2:]}"


def safe_ratio(numerator: float, denominator: float, percent: bool = True, digits: int = 1) -> float:
    """Division that returns 0 instead of raising on a zero denominator."""
    if not denominator:
        return 0.0
    value = numerator / denominator
    if percent:
        value *= 100
    return round(value, digits)


class LoginRateLimiter:
    """In-memory limiter for failed login attempts (per IP + e-mail).

    Suitable for a local single-process application; no external service.
    """

    def __init__(self, max_attempts: int = 5, window_seconds: int = 900):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts = {}
        self._lock = threading.Lock()

    def _key(self, ip: str, email: str) -> str:
        return f"{ip}|{(email or '').strip().lower()}"

    def _recent(self, key: str):
        now = time.time()
        attempts = [t for t in self._attempts.get(key, []) if now - t < self.window_seconds]
        self._attempts[key] = attempts
        return attempts

    def is_blocked(self, ip: str, email: str) -> bool:
        with self._lock:
            return len(self._recent(self._key(ip, email))) >= self.max_attempts

    def retry_after(self, ip: str, email: str) -> int:
        with self._lock:
            attempts = self._recent(self._key(ip, email))
            if not attempts:
                return 0
            return max(0, int(self.window_seconds - (time.time() - attempts[0])))

    def register_failure(self, ip: str, email: str) -> None:
        with self._lock:
            key = self._key(ip, email)
            self._recent(key)
            self._attempts.setdefault(key, []).append(time.time())

    def reset(self, ip: str, email: str) -> None:
        with self._lock:
            self._attempts.pop(self._key(ip, email), None)
