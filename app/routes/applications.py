import io

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)
from flask_login import current_user, login_required
from sqlalchemy import case, func

from app.constants import (
    APPLICATION_SORTS,
    APPLICATION_STATUSES,
    CONTRACT_TYPES,
    DOMAINS,
    PRIORITIES,
    PRIORITY_ORDER,
    STATUS_COLORS,
    STATUS_ICONS,
)
from app.extensions import db
from app.forms import ApplicationForm
from app.models import Application, Company, Reminder
from app.services.export_service import export_csv, export_xlsx
from app.utils.helpers import get_owned_or_404, local_now

applications_bp = Blueprint("applications", __name__)


def build_applications_query(user, args):
    """Build the filtered/sorted query for the list view from request args."""
    query = (
        db.select(Application)
        .join(Company, Application.company_id == Company.id)
        .where(Application.user_id == user.id)
        .options(db.contains_eager(Application.company))
    )
    search = (args.get("q") or "").strip()
    if search:
        term = search.lower()
        query = query.where(
            db.or_(
                func.lower(Application.job_title).contains(term, autoescape=True),
                func.lower(Company.name).contains(term, autoescape=True),
                func.lower(func.coalesce(Application.city, "")).contains(term, autoescape=True),
                func.lower(func.coalesce(Application.country, "")).contains(term, autoescape=True),
            )
        )
    filters = {
        "status": (Application.status, APPLICATION_STATUSES),
        "domain": (Application.domain, DOMAINS),
        "contract_type": (Application.contract_type, CONTRACT_TYPES),
        "priority": (Application.priority, PRIORITIES),
    }
    for arg, (column, allowed) in filters.items():
        value = args.get(arg)
        if value in allowed:
            query = query.where(column == value)
    company_id = args.get("company_id", type=int)
    if company_id:
        query = query.where(Application.company_id == company_id)

    priority_rank = case(
        *[(Application.priority == key, rank) for key, rank in PRIORITY_ORDER.items()], else_=0
    )
    sorts = {
        "created_desc": [Application.created_at.desc(), Application.id.desc()],
        "created_asc": [Application.created_at.asc(), Application.id.asc()],
        "application_date_desc": [Application.application_date.is_(None), Application.application_date.desc()],
        "deadline_asc": [Application.deadline.is_(None), Application.deadline.asc()],
        "priority_desc": [priority_rank.desc(), Application.created_at.desc()],
        "company_asc": [Company.name.asc(), Application.job_title.asc()],
        "title_asc": [Application.job_title.asc()],
    }
    sort = args.get("sort") if args.get("sort") in sorts else "created_desc"
    return query.order_by(*sorts[sort]), sort


def _user_companies():
    return db.session.execute(
        db.select(Company).filter_by(user_id=current_user.id).order_by(Company.name)
    ).scalars().all()


@applications_bp.route("/")
@login_required
def index():
    query, sort = build_applications_query(current_user, request.args)
    page = request.args.get("page", 1, type=int)
    pagination = db.paginate(query, page=page, per_page=current_app.config["ITEMS_PER_PAGE"], error_out=False)
    total_count = db.session.scalar(
        db.select(func.count(Application.id)).where(Application.user_id == current_user.id)
    )
    return render_template(
        "applications/index.html",
        pagination=pagination,
        applications=pagination.items,
        companies=_user_companies(),
        sort=sort,
        sorts=APPLICATION_SORTS,
        total_count=total_count,
        args=request.args,
    )


@applications_bp.route("/kanban")
@login_required
def kanban():
    applications = db.session.execute(
        db.select(Application)
        .filter_by(user_id=current_user.id)
        .options(db.joinedload(Application.company))
        .order_by(Application.updated_at.desc())
    ).scalars().all()
    columns = {key: [] for key in APPLICATION_STATUSES}
    for application in applications:
        columns.setdefault(application.status, []).append(application)
    return render_template(
        "applications/kanban.html",
        columns=columns,
        status_colors=STATUS_COLORS,
        status_icons=STATUS_ICONS,
        total=len(applications),
    )


def _fill_application(application, form):
    form.populate_obj(application)
    application.contact_id = form.contact_id.data or None
    application.offer_url = application.offer_url or None


@applications_bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = ApplicationForm()
    form.set_user(current_user)
    if request.method == "GET":
        preset_company = request.args.get("company_id", type=int)
        if preset_company:
            form.company_id.data = preset_company
        preset_status = request.args.get("status")
        if preset_status in APPLICATION_STATUSES:
            form.status.data = preset_status
    if len(form.company_id.choices) <= 1:
        flash("Ajoutez d'abord une entreprise avant de créer une candidature.", "info")
    if form.validate_on_submit():
        application = Application(user_id=current_user.id)
        _fill_application(application, form)
        db.session.add(application)
        db.session.commit()
        flash("La candidature a été ajoutée.", "success")
        return redirect(url_for("applications.detail", application_id=application.id))
    return render_template("applications/form.html", form=form, application=None)


@applications_bp.route("/<int:application_id>")
@login_required
def detail(application_id):
    application = get_owned_or_404(Application, application_id, current_user)
    reminders = application.reminders.order_by(Reminder.reminder_date).all()
    return render_template("applications/detail.html", application=application, reminders=reminders)


@applications_bp.route("/<int:application_id>/edit", methods=["GET", "POST"])
@login_required
def edit(application_id):
    application = get_owned_or_404(Application, application_id, current_user)
    form = ApplicationForm(obj=application)
    form.set_user(current_user)
    if request.method == "GET":
        form.contact_id.data = application.contact_id or 0
    if form.validate_on_submit():
        _fill_application(application, form)
        db.session.commit()
        flash("La candidature a été mise à jour.", "success")
        return redirect(url_for("applications.detail", application_id=application.id))
    return render_template("applications/form.html", form=form, application=application)


@applications_bp.route("/<int:application_id>/delete", methods=["POST"])
@login_required
def delete(application_id):
    application = get_owned_or_404(Application, application_id, current_user)
    db.session.delete(application)
    db.session.commit()
    flash("La candidature a été supprimée.", "success")
    return redirect(url_for("applications.index"))


@applications_bp.route("/<int:application_id>/status", methods=["POST"])
@login_required
def change_status(application_id):
    """Form fallback for the quick status change (works without JavaScript)."""
    application = get_owned_or_404(Application, application_id, current_user)
    try:
        application.change_status(request.form.get("status", ""))
    except ValueError:
        flash("Statut invalide.", "danger")
    else:
        db.session.commit()
        flash(f"Statut mis à jour : {application.status_label}.", "success")
    next_url = request.form.get("next")
    if next_url and next_url.startswith("/") and not next_url.startswith("//"):
        return redirect(next_url)
    return redirect(url_for("applications.detail", application_id=application.id))


def _export_filename(extension):
    return f"careertrack_candidatures_{local_now():%Y%m%d_%H%M}.{extension}"


@applications_bp.route("/export/csv")
@login_required
def export_csv_file():
    data = export_csv(current_user)
    return send_file(
        io.BytesIO(data),
        mimetype="text/csv; charset=utf-8",
        as_attachment=True,
        download_name=_export_filename("csv"),
    )


@applications_bp.route("/export/xlsx")
@login_required
def export_xlsx_file():
    data = export_xlsx(current_user)
    return send_file(
        io.BytesIO(data),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=_export_filename("xlsx"),
    )
