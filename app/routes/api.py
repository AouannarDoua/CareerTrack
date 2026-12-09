"""JSON endpoints used by the front-end (Fetch API).

All endpoints require authentication, only ever touch the current user's
records (404 otherwise) and every state-changing call is a POST protected by
the CSRF token sent in the ``X-CSRFToken`` header.
"""
from datetime import datetime, time, timedelta

from flask import Blueprint, jsonify, request, url_for
from flask_login import current_user, login_required

from app.constants import (
    APPLICATION_STATUSES,
    EVENT_COLORS,
    EVENT_TYPE_LABELS,
    STATUS_TECHNICAL_TEST,
    THEMES,
)
from app.extensions import db
from app.forms import ReminderForm
from app.models import Application, Company, Contact, Reminder
from app.routes.analytics import resolve_period
from app.services.analytics_service import compute_statistics
from app.services.notification_service import get_notifications
from app.utils.helpers import format_date_fr, get_owned_or_404, local_today, parse_iso_date

api_bp = Blueprint("api", __name__)


def _error(message, status=400):
    return jsonify({"ok": False, "error": message}), status


def _json_body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


# --- Statistics -------------------------------------------------------------------
@api_bp.route("/stats")
@login_required
def stats():
    start, end, _ = resolve_period(request.args)
    return jsonify({"ok": True, "stats": compute_statistics(current_user, start, end)})


# --- Calendar --------------------------------------------------------------------
def _event(event_id, title, start, event_type, all_day, extra):
    color = EVENT_COLORS.get(event_type, EVENT_COLORS["other"])
    return {
        "id": event_id,
        "title": title,
        "start": start.isoformat(),
        "allDay": all_day,
        "backgroundColor": color,
        "borderColor": color,
        "extendedProps": {"type": event_type, "type_label": EVENT_TYPE_LABELS.get(event_type, ""), **extra},
    }


@api_bp.route("/calendar/events")
@login_required
def calendar_events():
    start = parse_iso_date(request.args.get("start")) or (local_today() - timedelta(days=45))
    end = parse_iso_date(request.args.get("end")) or (local_today() + timedelta(days=45))
    start_dt, end_dt = datetime.combine(start, time.min), datetime.combine(end, time.max)
    events = []

    applications = db.session.execute(
        db.select(Application)
        .filter(Application.user_id == current_user.id)
        .filter(
            db.or_(
                Application.interview_date.between(start_dt, end_dt),
                Application.deadline.between(start, end),
                Application.follow_up_date.between(start, end),
            )
        )
        .options(db.joinedload(Application.company))
    ).scalars().all()

    for app_ in applications:
        extra = {
            "company": app_.company.name,
            "job_title": app_.job_title,
            "status": app_.status_label,
            "url": url_for("applications.detail", application_id=app_.id),
            "description": "",
        }
        if app_.interview_date and start_dt <= app_.interview_date <= end_dt:
            kind = "technical_test" if app_.status == STATUS_TECHNICAL_TEST else "interview"
            label = "Test technique" if kind == "technical_test" else "Entretien"
            events.append(
                _event(f"interview-{app_.id}", f"{label} · {app_.company.name}", app_.interview_date, kind, False, extra)
            )
        if app_.deadline and start <= app_.deadline <= end:
            events.append(
                _event(f"deadline-{app_.id}", f"Date limite · {app_.company.name}", app_.deadline, "deadline", True, extra)
            )
        if app_.follow_up_date and start <= app_.follow_up_date <= end:
            events.append(
                _event(f"followup-{app_.id}", f"Relance · {app_.company.name}", app_.follow_up_date, "follow_up", True, extra)
            )

    reminders = db.session.execute(
        db.select(Reminder)
        .filter(Reminder.user_id == current_user.id, Reminder.reminder_date.between(start_dt, end_dt))
        .options(db.joinedload(Reminder.application).joinedload(Application.company))
    ).scalars().all()
    for reminder in reminders:
        extra = {
            "description": reminder.description or "",
            "reminder_id": reminder.id,
            "is_completed": reminder.is_completed,
            "url": url_for("reminders.edit", reminder_id=reminder.id),
            "company": reminder.application.company.name if reminder.application else "",
            "job_title": reminder.application.job_title if reminder.application else "",
            "status": "Terminé" if reminder.is_completed else "À faire",
        }
        event = _event(
            f"reminder-{reminder.id}", reminder.title, reminder.reminder_date, reminder.reminder_type, False, extra
        )
        event["extendedProps"]["type_label"] = f"Rappel · {reminder.type_label}"
        if reminder.is_completed:
            event["classNames"] = ["event-completed"]
        events.append(event)

    return jsonify(events)


# --- Application status / Kanban --------------------------------------------------
def _apply_status(application_id, status):
    application = get_owned_or_404(Application, application_id, current_user)
    if status not in APPLICATION_STATUSES:
        return _error("Statut invalide.", 422)
    previous = application.status
    application.change_status(status)
    db.session.commit()
    return jsonify(
        {
            "ok": True,
            "id": application.id,
            "previous_status": previous,
            "status": application.status,
            "status_label": application.status_label,
            "status_color": application.status_color,
            "application_date": format_date_fr(application.application_date),
            "message": f"Statut mis à jour : {application.status_label}.",
        }
    )


@api_bp.route("/applications/<int:application_id>/status", methods=["POST", "PATCH"])
@login_required
def update_status(application_id):
    return _apply_status(application_id, _json_body().get("status"))


@api_bp.route("/kanban/move", methods=["POST"])
@login_required
def kanban_move():
    data = _json_body()
    try:
        application_id = int(data.get("application_id"))
    except (TypeError, ValueError):
        return _error("Identifiant de candidature invalide.", 422)
    return _apply_status(application_id, data.get("status"))


# --- Reminders ------------------------------------------------------------------
@api_bp.route("/reminders/<int:reminder_id>/complete", methods=["POST"])
@login_required
def complete_reminder(reminder_id):
    reminder = get_owned_or_404(Reminder, reminder_id, current_user)
    data = _json_body()
    reminder.is_completed = bool(data["completed"]) if "completed" in data else not reminder.is_completed
    db.session.commit()
    return jsonify(
        {
            "ok": True,
            "reminder": reminder.to_dict(),
            "message": "Rappel marqué comme terminé." if reminder.is_completed else "Rappel réactivé.",
        }
    )


@api_bp.route("/reminders", methods=["POST"])
@login_required
def create_reminder():
    """Create a reminder from the calendar modal (CSRF checked via header)."""
    form = ReminderForm(meta={"csrf": False})
    form.set_user(current_user)
    if not form.validate():
        errors = {name: msgs[0] for name, msgs in form.errors.items()}
        return jsonify({"ok": False, "error": "Le formulaire contient des erreurs.", "errors": errors}), 422
    reminder = Reminder(
        user_id=current_user.id,
        title=form.title.data,
        description=form.description.data or None,
        reminder_type=form.reminder_type.data,
        reminder_date=form.reminder_date.data,
        application_id=form.application_id.data or None,
        is_completed=False,
    )
    db.session.add(reminder)
    db.session.commit()
    return jsonify({"ok": True, "reminder": reminder.to_dict(), "message": "Le rappel a été ajouté."}), 201


# --- Notifications ---------------------------------------------------------------
@api_bp.route("/notifications")
@login_required
def notifications():
    data = get_notifications(current_user)
    for item in data["items"]:
        item["url"] = url_for("reminders.edit", reminder_id=item["id"])
    return jsonify({"ok": True, **data})


# --- Companies --------------------------------------------------------------------
@api_bp.route("/companies/<int:company_id>/contacts")
@login_required
def company_contacts(company_id):
    company = get_owned_or_404(Company, company_id, current_user)
    contacts = db.session.execute(
        db.select(Contact).filter_by(company_id=company.id, user_id=current_user.id).order_by(Contact.full_name)
    ).scalars().all()
    return jsonify({"ok": True, "contacts": [c.to_dict() for c in contacts]})


# --- Theme --------------------------------------------------------------------------
@api_bp.route("/theme", methods=["POST"])
@login_required
def save_theme():
    theme = _json_body().get("theme")
    if theme not in THEMES:
        return _error("Thème invalide.", 422)
    current_user.theme = theme
    db.session.commit()
    return jsonify({"ok": True, "theme": theme})
