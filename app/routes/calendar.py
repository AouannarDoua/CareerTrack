from flask import Blueprint, render_template
from flask_login import current_user, login_required

from app.constants import EVENT_COLORS, EVENT_TYPE_LABELS
from app.forms import ReminderForm

calendar_bp = Blueprint("calendar", __name__)


@calendar_bp.route("/")
@login_required
def index():
    form = ReminderForm()
    form.set_user(current_user)
    legend = [{"key": k, "label": EVENT_TYPE_LABELS[k], "color": c} for k, c in EVENT_COLORS.items()]
    return render_template("calendar/index.html", form=form, legend=legend)
