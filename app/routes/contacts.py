from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from app.extensions import db
from app.forms import ContactForm
from app.models import Application, Company, Contact
from app.utils.helpers import get_owned_or_404

contacts_bp = Blueprint("contacts", __name__)


@contacts_bp.route("/")
@login_required
def index():
    query = (
        db.select(Contact)
        .join(Company, Contact.company_id == Company.id)
        .where(Contact.user_id == current_user.id)
        .options(db.contains_eager(Contact.company))
    )
    search = (request.args.get("q") or "").strip()
    if search:
        term = search.lower()
        query = query.where(
            db.or_(
                func.lower(Contact.full_name).contains(term, autoescape=True),
                func.lower(func.coalesce(Contact.position, "")).contains(term, autoescape=True),
                func.lower(func.coalesce(Contact.email, "")).contains(term, autoescape=True),
                func.lower(Company.name).contains(term, autoescape=True),
            )
        )
    company_id = request.args.get("company_id", type=int)
    if company_id:
        query = query.where(Contact.company_id == company_id)
    query = query.order_by(Contact.full_name.asc())

    page = request.args.get("page", 1, type=int)
    pagination = db.paginate(query, page=page, per_page=12, error_out=False)
    companies = db.session.execute(
        db.select(Company).filter_by(user_id=current_user.id).order_by(Company.name)
    ).scalars().all()
    view = request.args.get("view", "cards") if request.args.get("view") in ("cards", "table") else "cards"
    return render_template(
        "contacts/index.html",
        pagination=pagination,
        contacts=pagination.items,
        companies=companies,
        args=request.args,
        view=view,
    )


@contacts_bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = ContactForm()
    form.set_user(current_user)
    if request.method == "GET":
        preset_company = request.args.get("company_id", type=int)
        if preset_company:
            form.company_id.data = preset_company
    if len(form.company_id.choices) <= 1:
        flash("Ajoutez d'abord une entreprise avant de créer un contact.", "info")
    if form.validate_on_submit():
        contact = Contact(user_id=current_user.id)
        form.populate_obj(contact)
        db.session.add(contact)
        db.session.commit()
        flash(f"Le contact « {contact.full_name} » a été ajouté.", "success")
        return redirect(url_for("contacts.detail", contact_id=contact.id))
    return render_template("contacts/form.html", form=form, contact=None)


@contacts_bp.route("/<int:contact_id>")
@login_required
def detail(contact_id):
    contact = get_owned_or_404(Contact, contact_id, current_user)
    applications = contact.applications.order_by(Application.created_at.desc()).all()
    return render_template("contacts/detail.html", contact=contact, applications=applications)


@contacts_bp.route("/<int:contact_id>/edit", methods=["GET", "POST"])
@login_required
def edit(contact_id):
    contact = get_owned_or_404(Contact, contact_id, current_user)
    form = ContactForm(obj=contact)
    form.set_user(current_user)
    if form.validate_on_submit():
        if form.company_id.data != contact.company_id and contact.applications.count():
            # Keep applications consistent: unlink the contact from applications of the former company
            for application in contact.applications:
                application.contact_id = None
        form.populate_obj(contact)
        db.session.commit()
        flash("Le contact a été mis à jour.", "success")
        return redirect(url_for("contacts.detail", contact_id=contact.id))
    return render_template("contacts/form.html", form=form, contact=contact)


@contacts_bp.route("/<int:contact_id>/delete", methods=["POST"])
@login_required
def delete(contact_id):
    contact = get_owned_or_404(Contact, contact_id, current_user)
    for application in contact.applications:
        application.contact_id = None
    db.session.delete(contact)
    db.session.commit()
    flash("Le contact a été supprimé.", "success")
    return redirect(url_for("contacts.index"))
