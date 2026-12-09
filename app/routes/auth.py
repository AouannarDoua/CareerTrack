from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.extensions import db
from app.forms import LoginForm, RegisterForm
from app.models import User
from app.utils.helpers import is_safe_redirect_url

auth_bp = Blueprint("auth", __name__)


def _limiter():
    return current_app.extensions["login_rate_limiter"]


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    form = RegisterForm()
    if form.validate_on_submit():
        user = User(full_name=form.full_name.data, email=form.email.data, theme="light")
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash(f"Bienvenue sur CareerTrack, {user.first_name} ! Votre compte a été créé.", "success")
        return redirect(url_for("dashboard.index"))
    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        ip = request.remote_addr or "unknown"
        limiter = _limiter()
        if limiter.is_blocked(ip, email):
            minutes = max(1, limiter.retry_after(ip, email) // 60)
            flash(
                f"Trop de tentatives de connexion. Réessayez dans environ {minutes} minute(s).",
                "danger",
            )
            return render_template("auth/login.html", form=form), 429

        user = db.session.execute(db.select(User).filter_by(email=email)).scalar_one_or_none()
        if user is None or not user.check_password(form.password.data):
            limiter.register_failure(ip, email)
            flash("Adresse e-mail ou mot de passe incorrect.", "danger")
            return render_template("auth/login.html", form=form), 401

        limiter.reset(ip, email)
        login_user(user, remember=form.remember.data)
        flash(f"Bon retour, {user.first_name} !", "success")
        next_url = request.args.get("next")
        if next_url and is_safe_redirect_url(next_url):
            return redirect(next_url)
        return redirect(url_for("dashboard.index"))
    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("Vous avez été déconnecté.", "info")
    return redirect(url_for("auth.login"))
