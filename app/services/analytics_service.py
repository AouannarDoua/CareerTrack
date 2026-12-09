"""Statistics computed dynamically from the current user's data.

Formulas (all rates are percentages rounded to one decimal place):

* ``total``           = number of applications of the user (in the period)
* ``submitted``       = applications whose status is not "À postuler"
* ``responded``       = submitted applications whose status is one of
                        "En cours de traitement", "Entretien", "Test technique",
                        "Acceptée" or "Refusée" (the company answered)
* ``response_rate``   = responded / submitted × 100        (0 when submitted = 0)
* ``acceptance_rate`` = accepted / submitted × 100         (0 when submitted = 0)
* ``interviews``      = applications with an interview date, or whose status is
                        "Entretien" / "Test technique"
* ``avg_per_week``    = submitted / number of weeks in the period
                        (weeks = days / 7, at least 1; 0 when there is no data)

The reference date of an application is its application date, or its creation
date when the application date is empty. Every division goes through
``safe_ratio`` which returns 0 instead of raising ZeroDivisionError.
"""
from collections import Counter, OrderedDict
from datetime import date, timedelta

from app.constants import (
    ACTIVE_STATUSES,
    APPLICATION_STATUSES,
    DOMAINS,
    RESPONDED_STATUSES,
    SOURCES,
    STATUS_ACCEPTED,
    STATUS_APPLIED,
    STATUS_COLORS,
    STATUS_INTERVIEW,
    STATUS_NO_RESPONSE,
    STATUS_REJECTED,
    STATUS_TECHNICAL_TEST,
    STATUS_TO_APPLY,
    SUBMITTED_STATUSES,
)
from app.extensions import db
from app.models import Application, Company, Reminder
from app.utils.helpers import local_now, local_today, month_label_fr, safe_ratio


def _user_applications(user, start=None, end=None):
    applications = db.session.execute(
        db.select(Application)
        .filter_by(user_id=user.id)
        .options(db.joinedload(Application.company))
    ).scalars().all()
    if start or end:
        applications = [
            a for a in applications
            if a.reference_date
            and (start is None or a.reference_date >= start)
            and (end is None or a.reference_date <= end)
        ]
    return applications


def _month_range(start: date, end: date):
    months = []
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        months.append((year, month))
        month += 1
        if month > 12:
            month, year = 1, year + 1
    return months


def _sorted_counter(counter: Counter, labels: dict = None, limit: int = None):
    items = counter.most_common(limit)
    return {
        "labels": [labels.get(k, k) if labels else k for k, _ in items],
        "values": [v for _, v in items],
    }


def compute_statistics(user, start: date = None, end: date = None) -> dict:
    """Return every indicator and chart dataset for ``user``."""
    applications = _user_applications(user, start, end)
    status_counts = Counter(a.status for a in applications)

    total = len(applications)
    submitted = sum(status_counts[s] for s in SUBMITTED_STATUSES)
    responded = sum(status_counts[s] for s in RESPONDED_STATUSES)
    accepted = status_counts[STATUS_ACCEPTED]
    interviews = sum(
        1 for a in applications
        if a.interview_date is not None or a.status in (STATUS_INTERVIEW, STATUS_TECHNICAL_TEST)
    )

    # ---- period used for monthly charts and the weekly average -------------------
    today = local_today()
    dates = [a.reference_date for a in applications if a.reference_date]
    period_end = end or max([today] + dates)
    if start:
        period_start = start
    elif dates:
        period_start = min(dates)
    else:
        period_start = today
    # Monthly charts show at least the last 6 months for readability
    chart_start = min(period_start, date(period_end.year, period_end.month, 1) - timedelta(days=150))
    if start:
        chart_start = start
    months = _month_range(chart_start.replace(day=1), period_end)

    monthly = OrderedDict(((y, m), 0) for y, m in months)
    for a in applications:
        if a.reference_date:
            key = (a.reference_date.year, a.reference_date.month)
            if key in monthly:
                monthly[key] += 1
    cumulative, running = [], 0
    for value in monthly.values():
        running += value
        cumulative.append(running)

    submitted_dates = [a.reference_date for a in applications if a.status in SUBMITTED_STATUSES and a.reference_date]
    if submitted_dates:
        span_start = start or min(submitted_dates)
        span_end = end or today
        weeks = max(1.0, ((span_end - span_start).days + 1) / 7)
        avg_per_week = round(len(submitted_dates) / weeks, 2)
    else:
        avg_per_week = 0.0

    by_status_keys = list(APPLICATION_STATUSES.keys())
    return {
        "total": total,
        "to_apply": status_counts[STATUS_TO_APPLY],
        "applied": status_counts[STATUS_APPLIED],
        "in_progress": sum(status_counts[s] for s in ACTIVE_STATUSES),
        "interviews": interviews,
        "accepted": accepted,
        "rejected": status_counts[STATUS_REJECTED],
        "no_response": status_counts[STATUS_NO_RESPONSE],
        "submitted": submitted,
        "responded": responded,
        "response_rate": safe_ratio(responded, submitted),
        "acceptance_rate": safe_ratio(accepted, submitted),
        "avg_per_week": avg_per_week,
        "period": {
            "start": start.isoformat() if start else None,
            "end": end.isoformat() if end else None,
        },
        "charts": {
            "by_status": {
                "keys": by_status_keys,
                "labels": [APPLICATION_STATUSES[s] for s in by_status_keys],
                "values": [status_counts[s] for s in by_status_keys],
                "colors": [STATUS_COLORS[s] for s in by_status_keys],
            },
            "by_month": {
                "labels": [month_label_fr(y, m) for y, m in monthly.keys()],
                "values": list(monthly.values()),
            },
            "evolution": {
                "labels": [month_label_fr(y, m) for y, m in monthly.keys()],
                "values": cumulative,
            },
            "by_domain": _sorted_counter(Counter(a.domain for a in applications), DOMAINS),
            "by_source": _sorted_counter(Counter(a.source for a in applications), SOURCES),
            "by_country": _sorted_counter(
                Counter((a.country or "Non renseigné").strip() or "Non renseigné" for a in applications)
            ),
            "by_company": _sorted_counter(Counter(a.company.name for a in applications), limit=10),
        },
    }


def dashboard_lists(user, limit: int = 5) -> dict:
    """Lists displayed on the dashboard (latest items and upcoming events)."""
    now = local_now()
    today = local_today()

    latest = db.session.execute(
        db.select(Application)
        .filter_by(user_id=user.id)
        .options(db.joinedload(Application.company))
        .order_by(Application.created_at.desc(), Application.id.desc())
        .limit(limit)
    ).scalars().all()

    interviews = db.session.execute(
        db.select(Application)
        .filter(Application.user_id == user.id, Application.interview_date >= now)
        .options(db.joinedload(Application.company))
        .order_by(Application.interview_date)
        .limit(limit)
    ).scalars().all()

    follow_ups = db.session.execute(
        db.select(Reminder)
        .filter(
            Reminder.user_id == user.id,
            Reminder.is_completed.is_(False),
            Reminder.reminder_type == "follow_up",
        )
        .order_by(Reminder.reminder_date)
        .limit(limit)
    ).scalars().all()

    application_follow_ups = db.session.execute(
        db.select(Application)
        .filter(
            Application.user_id == user.id,
            Application.follow_up_date >= today,
            Application.status.notin_([STATUS_ACCEPTED, STATUS_REJECTED]),
        )
        .options(db.joinedload(Application.company))
        .order_by(Application.follow_up_date)
        .limit(limit)
    ).scalars().all()

    deadlines = db.session.execute(
        db.select(Application)
        .filter(
            Application.user_id == user.id,
            Application.deadline >= today,
            Application.deadline <= today + timedelta(days=21),
            Application.status == STATUS_TO_APPLY,
        )
        .options(db.joinedload(Application.company))
        .order_by(Application.deadline)
        .limit(limit)
    ).scalars().all()

    return {
        "latest": latest,
        "interviews": interviews,
        "follow_ups": follow_ups,
        "application_follow_ups": application_follow_ups,
        "deadlines": deadlines,
        "today": today,
    }


def company_status_breakdown(company) -> list:
    """Number of applications per status for one company (detail page)."""
    counts = Counter(
        row[0] for row in db.session.execute(
            db.select(Application.status).filter_by(company_id=company.id, user_id=company.user_id)
        ).all()
    )
    return [
        {"key": key, "label": label, "count": counts[key], "color": STATUS_COLORS[key]}
        for key, label in APPLICATION_STATUSES.items()
        if counts[key]
    ]


def distinct_company_values(user, column):
    """Distinct non-empty values of a company column (used by filters)."""
    rows = db.session.execute(
        db.select(column).where(Company.user_id == user.id, column.isnot(None), column != "").distinct().order_by(column)
    ).all()
    return [r[0] for r in rows]
