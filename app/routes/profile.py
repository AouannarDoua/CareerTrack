from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required, logout_user

from app.extensions import db
from app.forms import DeleteAccountForm, PasswordForm, ProfileForm, ThemeForm
from app.models import Application, Company, Contact, Reminder

profile_bp = Blueprint("profile", __name__)


def _render(profile_form=None, password_form=None, theme_form=None, delete_form=None, status=200):
    profile_form = profile_form or ProfileForm(obj=current_user)
    password_form = password_form or PasswordForm()
    theme_form = theme_form or ThemeForm(theme=current_user.theme)
    delete_form = delete_form or DeleteAccountForm()
    counts = {
        "applications": current_user.applications.count(),
        "companies": current_user.companies.count(),
        "contacts": current_user.contacts.count(),
        "reminders": current_user.reminders.count(),
    }
    return (
        render_template(
            "profile/index.html",
            profile_form=profile_form,
            password_form=password_form,
            theme_form=theme_form,
            delete_form=delete_form,
            counts=counts,
        ),
        status,
    )


@profile_bp.route("/")
@login_required
def index():
    return _render()


@profile_bp.route("/update", methods=["POST"])
@login_required
def update():
    form = ProfileForm()
    if form.validate_on_submit():
        current_user.full_name = " ".join(form.full_name.data.split())
        current_user.email = form.email.data
        db.session.commit()
        flash("Vos informations ont été mises à jour.", "success")
        return redirect(url_for("profile.index"))
    return _render(profile_form=form, status=400)


@profile_bp.route("/password", methods=["POST"])
@login_required
def change_password():
    form = PasswordForm()
    if form.validate_on_submit():
        current_user.set_password(form.new_password.data)
        db.session.commit()
        flash("Votre mot de passe a été modifié.", "success")
        return redirect(url_for("profile.index"))
    return _render(password_form=form, status=400)


@profile_bp.route("/theme", methods=["POST"])
@login_required
def change_theme():
    form = ThemeForm()
    if form.validate_on_submit():
        current_user.theme = form.theme.data
        db.session.commit()
        flash("Le thème a été enregistré.", "success")
        return redirect(url_for("profile.index"))
    return _render(theme_form=form, status=400)


@profile_bp.route("/delete", methods=["POST"])
@login_required
def delete_account():
    form = DeleteAccountForm()
    if form.validate_on_submit():
        user = current_user._get_current_object()
        # Explicit order respects the foreign keys (RESTRICT on companies)
        for model in (Reminder, Application, Contact, Company):
            db.session.execute(db.delete(model).where(model.user_id == user.id))
        logout_user()
        db.session.delete(user)
        db.session.commit()
        flash("Votre compte et toutes vos données ont été supprimés.", "info")
        return redirect(url_for("main.landing"))
    flash("La suppression du compte a échoué : vérifiez les champs.", "danger")
    return _render(delete_form=form, status=400)
