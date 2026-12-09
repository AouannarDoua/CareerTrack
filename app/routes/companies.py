from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from app.extensions import db
from app.forms import CompanyForm
from app.models import Application, Company, Contact
from app.services.analytics_service import company_status_breakdown, distinct_company_values
from app.utils.helpers import get_owned_or_404

companies_bp = Blueprint("companies", __name__)


@companies_bp.route("/")
@login_required
def index():
    application_count = (
        db.select(func.count(Application.id))
        .where(Application.company_id == Company.id)
        .correlate(Company)
        .scalar_subquery()
    )
    contact_count = (
        db.select(func.count(Contact.id)).where(Contact.company_id == Company.id).correlate(Company).scalar_subquery()
    )
    query = db.select(Company, application_count.label("app_count"), contact_count.label("contact_count")).where(
        Company.user_id == current_user.id
    )
    search = (request.args.get("q") or "").strip()
    if search:
        term = search.lower()
        query = query.where(
            db.or_(
                func.lower(Company.name).contains(term, autoescape=True),
                func.lower(func.coalesce(Company.sector, "")).contains(term, autoescape=True),
                func.lower(func.coalesce(Company.city, "")).contains(term, autoescape=True),
            )
        )
    sector = request.args.get("sector")
    if sector:
        query = query.where(Company.sector == sector)
    country = request.args.get("country")
    if country:
        query = query.where(Company.country == country)
    sort = request.args.get("sort", "name")
    order = {
        "name": [Company.name.asc()],
        "recent": [Company.created_at.desc()],
        "applications": [application_count.desc(), Company.name.asc()],
    }.get(sort, [Company.name.asc()])
    query = query.order_by(*order)

    page = request.args.get("page", 1, type=int)
    per_page = current_app.config["ITEMS_PER_PAGE"]
    total = db.session.scalar(db.select(func.count()).select_from(query.order_by(None).subquery()))
    rows = db.session.execute(query.limit(per_page).offset((max(page, 1) - 1) * per_page)).all()
    pagination = _SimplePagination(page=max(page, 1), per_page=per_page, total=total)

    return render_template(
        "companies/index.html",
        rows=rows,
        pagination=pagination,
        sectors=distinct_company_values(current_user, Company.sector),
        countries=distinct_company_values(current_user, Company.country),
        args=request.args,
        sort=sort,
    )


class _SimplePagination:
    """Minimal pagination object compatible with components/pagination.html."""

    def __init__(self, page, per_page, total):
        self.page = page
        self.per_page = per_page
        self.total = total or 0
        self.pages = max(1, -(-self.total // per_page))
        self.has_prev = page > 1
        self.has_next = page < self.pages
        self.prev_num = page - 1 if self.has_prev else None
        self.next_num = page + 1 if self.has_next else None

    def iter_pages(self, left_edge=1, left_current=2, right_current=2, right_edge=1):
        last = 0
        for num in range(1, self.pages + 1):
            if (
                num <= left_edge
                or (self.page - left_current <= num <= self.page + right_current)
                or num > self.pages - right_edge
            ):
                if last + 1 != num:
                    yield None
                yield num
                last = num


@companies_bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = CompanyForm()
    if form.validate_on_submit():
        company = Company(user_id=current_user.id)
        form.populate_obj(company)
        db.session.add(company)
        db.session.commit()
        flash(f"L'entreprise « {company.name} » a été ajoutée.", "success")
        return redirect(url_for("companies.detail", company_id=company.id))
    return render_template("companies/form.html", form=form, company=None)


@companies_bp.route("/<int:company_id>")
@login_required
def detail(company_id):
    company = get_owned_or_404(Company, company_id, current_user)
    applications = company.applications.order_by(Application.created_at.desc()).all()
    contacts = company.contacts.order_by(Contact.full_name).all()
    return render_template(
        "companies/detail.html",
        company=company,
        applications=applications,
        contacts=contacts,
        breakdown=company_status_breakdown(company),
    )


@companies_bp.route("/<int:company_id>/edit", methods=["GET", "POST"])
@login_required
def edit(company_id):
    company = get_owned_or_404(Company, company_id, current_user)
    form = CompanyForm(obj=company)
    if form.validate_on_submit():
        form.populate_obj(company)
        db.session.commit()
        flash("L'entreprise a été mise à jour.", "success")
        return redirect(url_for("companies.detail", company_id=company.id))
    return render_template("companies/form.html", form=form, company=company)


@companies_bp.route("/<int:company_id>/delete", methods=["POST"])
@login_required
def delete(company_id):
    company = get_owned_or_404(Company, company_id, current_user)
    applications = company.applications.count()
    contacts = company.contacts.count()
    if applications or contacts:
        flash(
            f"Impossible de supprimer « {company.name} » : elle est associée à {applications} candidature(s) "
            f"et {contacts} contact(s). Supprimez-les ou réaffectez-les d'abord.",
            "danger",
        )
        return redirect(url_for("companies.detail", company_id=company.id))
    db.session.delete(company)
    db.session.commit()
    flash("L'entreprise a été supprimée.", "success")
    return redirect(url_for("companies.index"))
