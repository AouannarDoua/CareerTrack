"""In-app notifications and reminder categorisation (no external service)."""
from datetime import datetime, time, timedelta

from app.extensions import db
from app.models import Reminder
from app.utils.helpers import format_date_fr, local_now

# A reminder is "close" when it is due within this delay
UPCOMING_WINDOW = timedelta(hours=48)


def get_notifications(user, limit: int = 8) -> dict:
    """Overdue reminders and reminders due within the next 48 hours."""
    now = local_now()
    reminders = db.session.execute(
        db.select(Reminder)
        .filter(
            Reminder.user_id == user.id,
            Reminder.is_completed.is_(False),
            Reminder.reminder_date <= now + UPCOMING_WINDOW,
        )
        .order_by(Reminder.reminder_date)
    ).scalars().all()

    items = []
    for reminder in reminders[:limit]:
        data = reminder.to_dict()
        data["date_label"] = format_date_fr(reminder.reminder_date, with_time=True)
        items.append(data)
    overdue = sum(1 for r in reminders if r.reminder_date < now)
    return {"count": len(reminders), "overdue": overdue, "items": items}


def categorize_reminders(user) -> dict:
    """Split reminders into overdue / today / upcoming / completed."""
    now = local_now()
    start_of_day = datetime.combine(now.date(), time.min)
    end_of_day = start_of_day + timedelta(days=1)

    reminders = db.session.execute(
        db.select(Reminder)
        .filter_by(user_id=user.id)
        .options(db.joinedload(Reminder.application))
        .order_by(Reminder.reminder_date)
    ).scalars().all()

    groups = {"overdue": [], "today": [], "upcoming": [], "completed": []}
    for reminder in reminders:
        if reminder.is_completed:
            groups["completed"].append(reminder)
        elif reminder.reminder_date < now:
            groups["overdue"].append(reminder)
        elif reminder.reminder_date < end_of_day:
            groups["today"].append(reminder)
        else:
            groups["upcoming"].append(reminder)
    groups["completed"].sort(key=lambda r: r.reminder_date, reverse=True)
    return groups
