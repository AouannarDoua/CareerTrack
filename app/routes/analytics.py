from datetime import timedelta

from flask import Blueprint, render_template, request
from flask_login import current_user, login_required

from app.services.analytics_service import compute_statistics
from app.utils.helpers import local_today, parse_iso_date

analytics_bp = Blueprint("analytics", __name__)

PERIOD_PRESETS = {
    "all": ("Toute la période", None),
    "30d": ("30 derniers jours", 30),
    "90d": ("3 derniers mois", 90),
    "180d": ("6 derniers mois", 180),
    "365d": ("12 derniers mois", 365),
    "custom": ("Personnalisée", None),
}


def resolve_period(args):
    """Translate request args into (start, end, preset_key)."""
    preset = args.get("period", "all")
    if preset not in PERIOD_PRESETS:
        preset = "all"
    if preset == "custom":
        start, end = parse_iso_date(args.get("start")), parse_iso_date(args.get("end"))
        if start and end and start > end:
            start, end = end, start
        return start, end, preset
    days = PERIOD_PRESETS[preset][1]
    if days:
        today = local_today()
        return today - timedelta(days=days - 1), today, preset
    return None, None, preset


@analytics_bp.route("/")
@login_required
def index():
    start, end, preset = resolve_period(request.args)
    stats = compute_statistics(current_user, start, end)
    return render_template(
        "analytics/index.html",
        stats=stats,
        presets=PERIOD_PRESETS,
        preset=preset,
        start=start,
        end=end,
        query_string=request.query_string.decode("utf-8", "ignore"),
    )
