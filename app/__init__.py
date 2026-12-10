"""Application Factory centrale di MPP (Military Professional Profile)."""

from pathlib import Path

from flask import Flask, url_for
from flask_login import LoginManager
from sqlalchemy import event

from app.admin import admin
from app.auth import auth
from app.config import Config
from app.main import main
from app.models.models import User, db


def _abilita_chiavi_esterne_sqlite(connection, _record):
    """Abilita i vincoli FOREIGN KEY su ogni connessione SQLite (disattivati di default)."""
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def create_app(config=None):
    """Costruisce e configura l'istanza Flask dell'applicazione."""
    app = Flask(__name__)
    app.config.from_object(Config)

    # Cartella upload allegati carriera (fuori da static/ per richiedere autorizzazione)
    app.config["CAREER_UPLOAD_FOLDER"] = (
        Path(app.instance_path) / "uploads" / "career"
    )

    if config is not None:
        app.config.update(config)

    # Inizializzazione SQLAlchemy + foreign keys per SQLite
    db.init_app(app)
    with app.app_context():
        if db.engine.dialect.name == "sqlite":
            event.listen(db.engine, "connect", _abilita_chiavi_esterne_sqlite)

    # Cartelle necessarie per allegati, foto profilo e stemmi reggimenti
    for cartella in (
        app.config["CAREER_UPLOAD_FOLDER"],
        Path(app.root_path) / "static" / "images" / "profiles",
        Path(app.root_path) / "static" / "images" / "reggimenti",
    ):
        Path(cartella).mkdir(parents=True, exist_ok=True)

    # Configurazione Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = (
        "Per accedere a questa pagina devi effettuare il login."
    )
    login_manager.login_message_category = "error"

    @login_manager.user_loader
    def carica_utente(user_id):
        """Carica l'utente autenticato dal database tramite ID di sessione."""
        return db.session.get(User, int(user_id))

    # Registrazione Blueprint
    app.register_blueprint(auth)
    app.register_blueprint(main)
    app.register_blueprint(admin)

    @app.template_filter("media_url")
    def media_url(valore):
        """Restituisce un URL diretto se esterno/assoluto, altrimenti url_for('static', ...)."""
        if not valore:
            return ""
        if valore.startswith(("http://", "https://", "/")):
            return valore
        return url_for("static", filename=valore)

    # Crea automaticamente le tabelle se il database è vuoto (disattivabile con AUTO_CREATE_DB=False)
    if app.config.get("AUTO_CREATE_DB", True):
        with app.app_context():
            db.create_all()

    return app
