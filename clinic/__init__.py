"""Shifa Q: token booking and practice software for small clinics."""
import os

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from .extensions import csrf, db, login_manager

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(_HERE, ".env"))


def create_app(test_config=None):
    from .config import Config

    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    if not app.config["SQLALCHEMY_DATABASE_URI"].startswith("postgresql"):
        app.config.pop("SQLALCHEMY_ENGINE_OPTIONS", None)      # Postgres-only pool settings
    if app.config.get("IS_PRODUCTION") and not os.getenv("SECRET_KEY"):
        raise RuntimeError("Set SECRET_KEY in the environment for production.")

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = None

    from .models import User

    @login_manager.user_loader
    def load_user(raw):
        try:
            uid, key = raw.split(":", 1)
        except ValueError:
            return None
        user = db.session.get(User, int(uid)) if uid.isdigit() else None
        return user if user and user.session_key == key else None

    from . import i18n
    from .catalog import AREA_UR, SPECIALTIES, spec_name
    app.jinja_env.globals.update(t=i18n.t, current_lang=i18n.current_lang, SPECIALTIES=SPECIALTIES,
                                 spec_name=spec_name, AREA_UR=AREA_UR)

    from .api import bp as api_bp
    from .auth import bp as auth_bp
    from .doctor import bp as doctor_bp
    from .patient import bp as patient_bp
    for bp in (auth_bp, patient_bp, doctor_bp, api_bp):
        app.register_blueprint(bp)

    @app.after_request
    def headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        resp.headers.setdefault("Permissions-Policy", "microphone=(self), geolocation=(self), camera=()")
        return resp

    def _json():
        return request.path.startswith("/api/")

    @app.errorhandler(404)
    def not_found(_e):
        if _json():
            return jsonify(ok=False, error="not_found"), 404
        return render_template("error.html", code=404), 404

    @app.errorhandler(500)
    def server_error(_e):
        db.session.rollback()
        if _json():
            return jsonify(ok=False, error="server_error"), 500
        return render_template("error.html", code=500), 500

    from .seed import ensure_seeded, register_cli
    register_cli(app)

    with app.app_context():
        db.create_all()
        if not app.config.get("TESTING"):
            ensure_seeded()
    return app
