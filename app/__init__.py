"""CareerTrack application factory."""
import os

from flask import Flask, jsonify, render_template, request
from flask_wtf.csrf import CSRFError
from sqlalchemy import event
from sqlalchemy.engine import Engine
from werkzeug.middleware.proxy_fix import ProxyFix

from config import config_by_name

from . import constants
from .extensions import csrf, db, login_manager, migrate
from .utils.helpers import LoginRateLimiter, format_date_fr, local_now


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    """SQLite (used by the test suite) ignores foreign keys unless asked."""
    if dbapi_connection.__class__.__module__.startswith("sqlite3"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def create_app(config_name: str = None) -> Flask:
    config_name = config_name or os.environ.get("FLASK_CONFIG", "development")
    app = Flask(__name__)
    app.config.from_object(config_by_name.get(config_name, config_by_name["default"]))

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError(
            "SECRET_KEY est manquante. Copiez .env.example vers .env et renseignez une clé secrète."
        )

    if app.config.get("PROXY_FIX_HOPS"):
        # Behind Nginx: use X-Forwarded-For/Proto/Host so that request.remote_addr
        # (login rate limiting), url_for(..., _external=True) and redirects are correct.
        hops = app.config["PROXY_FIX_HOPS"]
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=hops, x_proto=hops, x_host=hops)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    app.extensions["login_rate_limiter"] = LoginRateLimiter(
        app.config["LOGIN_MAX_ATTEMPTS"], app.config["LOGIN_LOCKOUT_SECONDS"]
    )

    from . import models  # noqa: F401  (register models and integrity listeners)

    _register_blueprints(app)
    _register_login(app)
    _register_error_handlers(app)
    _register_template_helpers(app)
    _register_security_headers(app)
    return app


def _register_blueprints(app: Flask) -> None:
    from .routes.analytics import analytics_bp
    from .routes.api import api_bp
    from .routes.applications import applications_bp
    from .routes.auth import auth_bp
    from .routes.calendar import calendar_bp
    from .routes.companies import companies_bp
    from .routes.contacts import contacts_bp
    from .routes.dashboard import dashboard_bp
    from .routes.main import main_bp
    from .routes.profile import profile_bp
    from .routes.reminders import reminders_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(dashboard_bp, url_prefix="/dashboard")
    app.register_blueprint(applications_bp, url_prefix="/applications")
    app.register_blueprint(companies_bp, url_prefix="/companies")
    app.register_blueprint(contacts_bp, url_prefix="/contacts")
    app.register_blueprint(reminders_bp, url_prefix="/reminders")
    app.register_blueprint(calendar_bp, url_prefix="/calendar")
    app.register_blueprint(analytics_bp, url_prefix="/analytics")
    app.register_blueprint(profile_bp, url_prefix="/profile")
    app.register_blueprint(api_bp, url_prefix="/api")


def _register_login(app: Flask) -> None:
    from .models import User

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    @login_manager.unauthorized_handler
    def unauthorized():
        from flask import flash, redirect, url_for

        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": "Authentification requise."}), 401
        flash(login_manager.login_message, "warning")
        return redirect(url_for("auth.login", next=request.full_path if request.method == "GET" else None))


def _wants_json() -> bool:
    return request.path.startswith("/api/") or request.accept_mimetypes.best == "application/json"


def _register_error_handlers(app: Flask) -> None:
    messages = {
        400: ("Requête invalide", "La requête envoyée est incorrecte ou incomplète."),
        403: ("Accès refusé", "Vous n'avez pas l'autorisation d'accéder à cette ressource."),
        404: ("Page introuvable", "La page ou l'élément demandé n'existe pas ou a été supprimé."),
        405: ("Méthode non autorisée", "Cette action n'est pas autorisée avec cette méthode."),
        500: ("Erreur interne", "Une erreur inattendue est survenue. Veuillez réessayer."),
    }

    def render_error(code, description=None):
        title, message = messages.get(code, messages[500])
        if _wants_json():
            return jsonify({"ok": False, "error": description or message}), code
        template = f"errors/{code}.html" if code in (400, 403, 404, 500) else "errors/400.html"
        return render_template(template, code=code, title=title, message=description or message), code

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        return render_error(400, "Le jeton de sécurité (CSRF) est manquant ou a expiré. Rechargez la page.")

    @app.errorhandler(400)
    def bad_request(error):
        return render_error(400)

    @app.errorhandler(403)
    def forbidden(error):
        return render_error(403)

    @app.errorhandler(404)
    def not_found(error):
        return render_error(404)

    @app.errorhandler(405)
    def method_not_allowed(error):
        return render_error(405)

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_error(500)


def _register_template_helpers(app: Flask) -> None:
    app.jinja_env.filters["date_fr"] = format_date_fr
    app.jinja_env.filters["datetime_fr"] = lambda v: format_date_fr(v, with_time=True)
    app.jinja_env.filters["input_date"] = lambda v: v.strftime("%Y-%m-%d") if v else ""

    from flask import url_for

    def url_with_args(**overrides):
        """Current URL with some query-string arguments replaced (pagination, sorting)."""
        args = request.args.to_dict()
        for key, value in overrides.items():
            if value is None:
                args.pop(key, None)
            else:
                args[key] = value
        return url_for(request.endpoint, **(request.view_args or {}), **args)

    # Globals are also visible inside imported macros
    app.jinja_env.globals["C"] = constants
    app.jinja_env.globals["url_with_args"] = url_with_args

    @app.context_processor
    def inject_globals():
        return {"now": local_now(), "current_year": local_now().year}


def _register_security_headers(app: Flask) -> None:
    csp = (
        "default-src 'self'; "
        "script-src 'self' https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
        "font-src 'self' data: https://fonts.gstatic.com https://cdn.jsdelivr.net; "
        "img-src 'self' data: https:; "
        "connect-src 'self' https://cdn.jsdelivr.net; "
        "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    )

    @app.after_request
    def set_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Content-Security-Policy", csp)
        return response
