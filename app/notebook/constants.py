"""Shared constants, timezone helpers, and query predicates for Mistake Notebook."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import or_

REMEDIATION_MARKER = "__REMEDIATION_ENGINE__"
VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")

# Spaced repetition intervals (in days) for correct_streak = 1, 2, 3, >=4
REVIEW_INTERVAL_DAYS = {1: 3, 2: 7, 3: 14}
MAX_INTERVAL_DAYS = 30
MASTERY_STREAK_THRESHOLD = 3
MAX_NOTE_LENGTH = 2000

VALID_MODES = ("mistakes_only", "adaptive_remediation")
VALID_CRITERIA = ("selected", "due", "most_wrong", "recent", "random")
VALID_STATUSES = ("NEW", "REVIEWING", "MASTERED")
VALID_SORTS = (
    "recent",
    "oldest",
    "most_wrong",
    "least_wrong",
    "difficulty_desc",
    "difficulty_asc",
    "due_first",
)
VALID_SOURCES = ("mistake", "weak_topic", "challenge")

# Clock hook for deterministic testing (monkeypatchable)
_clock_override = None


def now_utc():
    """Return current UTC-aware datetime (uses override if set in tests)."""
    if _clock_override is not None:
        dt = _clock_override()
    else:
        dt = datetime.now(timezone.utc)
    return ensure_utc(dt)


def ensure_utc(dt):
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def to_vn_date(dt):
    """Convert a datetime to a calendar date in Asia/Ho_Chi_Minh."""
    if dt is None:
        return None
    return ensure_utc(dt).astimezone(VN_TZ).date()


def vn_day_start_utc(vn_date):
    """Return UTC datetime corresponding to 00:00:00 of the given VN date."""
    return datetime(
        vn_date.year, vn_date.month, vn_date.day, tzinfo=VN_TZ
    ).astimezone(timezone.utc)


def is_due(next_review_at, now=None):
    """True if item is due for review (missing schedule counts as due immediately)."""
    if next_review_at is None:
        return True
    ref = ensure_utc(now or now_utc())
    return ref >= ensure_utc(next_review_at)


def not_remediation_assessment_expr(assessment_model=None):
    """SQLAlchemy predicate excluding internal remediation container assessments."""
    if assessment_model is None:
        from app.models import Assessment
        assessment_model = Assessment
    return or_(
        assessment_model.description.is_(None),
        assessment_model.description != REMEDIATION_MARKER,
    )


def not_internal_assessment_expr(assessment_model=None):
    """SQLAlchemy predicate excluding both Adaptive and Remediation containers."""
    from app.common.adaptive import ADAPTIVE_MARKER

    if assessment_model is None:
        from app.models import Assessment
        assessment_model = Assessment
    return or_(
        assessment_model.description.is_(None),
        assessment_model.description.notin_((ADAPTIVE_MARKER, REMEDIATION_MARKER)),
    )


def interval_days_for_streak(streak):
    if streak <= 0:
        return 1
    return REVIEW_INTERVAL_DAYS.get(streak, MAX_INTERVAL_DAYS)
