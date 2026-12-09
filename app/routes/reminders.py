from datetime import datetime, time

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.forms import ReminderForm
from app.models import Reminder
from app.services.notification_service import categorize_reminders
from app.utils.helpers import get_owned_or_404, parse_iso_date

reminders_bp = Blueprint("reminders", __name__)


@reminders_bp.route("/")
@login_required
def index():
    groups = categorize_reminders(current_user)
    active = request.args.get("tab", "overdue" if groups["overdue"] else "today")
    if active not in groups:
        active = "today"
    return render_template("reminders/index.html", groups=groups, active=active)


@reminders_bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = ReminderForm()
    form.set_user(current_user)
    if request.method == "GET":
        preset_app = request.args.get("application_id", type=int)
        if preset_app:
            form.application_id.data = preset_app
        preset_date = parse_iso_date(request.args.get("date"))
        if preset_date:
            form.reminder_date.data = datetime.combine(preset_date, time(9, 0))
        preset_type = request.args.get("type")
        if preset_type:
            form.reminder_type.data = preset_type
    if form.validate_on_submit():
        reminder = Reminder(user_id=current_user.id)
        form.populate_obj(reminder)
        reminder.application_id = form.application_id.data or None
        db.session.add(reminder)
        db.session.commit()
        flash("Le rappel a été créé.", "success")
        return redirect(url_for("reminders.index"))
    return render_template("reminders/form.html", form=form, reminder=None)


@reminders_bp.route("/<int:reminder_id>/edit", methods=["GET", "POST"])
@login_required
def edit(reminder_id):
    reminder = get_owned_or_404(Reminder, reminder_id, current_user)
    form = ReminderForm(obj=reminder)
    form.set_user(current_user)
    if request.method == "GET":
        form.application_id.data = reminder.application_id or 0
    if form.validate_on_submit():
        form.populate_obj(reminder)
        reminder.application_id = form.application_id.data or None
        db.session.commit()
        flash("Le rappel a été mis à jour.", "success")
        return redirect(url_for("reminders.index"))
    return render_template("reminders/form.html", form=form, reminder=reminder)


@reminders_bp.route("/<int:reminder_id>/toggle", methods=["POST"])
@login_required
def toggle(reminder_id):
    reminder = get_owned_or_404(Reminder, reminder_id, current_user)
    reminder.is_completed = not reminder.is_completed
    db.session.commit()
    flash("Rappel marqué comme terminé." if reminder.is_completed else "Rappel réactivé.", "success")
    return redirect(url_for("reminders.index"))


@reminders_bp.route("/<int:reminder_id>/delete", methods=["POST"])
@login_required
def delete(reminder_id):
    reminder = get_owned_or_404(Reminder, reminder_id, current_user)
    db.session.delete(reminder)
    db.session.commit()
    flash("Le rappel a été supprimé.", "success")
    return redirect(url_for("reminders.index"))
