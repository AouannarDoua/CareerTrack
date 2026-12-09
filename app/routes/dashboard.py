from flask import Blueprint, render_template
from flask_login import current_user, login_required

from app.services.analytics_service import compute_statistics, dashboard_lists

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@login_required
def index():
    stats = compute_statistics(current_user)
    lists = dashboard_lists(current_user)
    return render_template("dashboard/index.html", stats=stats, lists=lists)
