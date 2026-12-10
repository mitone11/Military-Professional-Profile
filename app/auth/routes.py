from datetime import datetime, timezone
import time

from flask import (
    Blueprint,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import current_user, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from app.models.models import User, db

# Blueprint per l'autenticazione: tutte le route qui hanno prefisso /auth
auth = Blueprint("auth", __name__, url_prefix="/auth")


def _aggiorna_presenza(user, online=True):
    """Aggiorna last_seen_at sul DB (al massimo ogni 30s mentre è online)."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    intervallo = current_app.config["AUTH_INTERVALLO_SYNC_PRESENZA"]
    if online and user.last_seen_at and (now - user.last_seen_at).total_seconds() < intervallo:
        return
    try:
        user.last_seen_at = now if online else None
        db.session.commit()
    except Exception:
        db.session.rollback()


def _chiudi_sessione():
    """Segna l'utente offline (se autenticato), fa logout e svuota la sessione."""
    if current_user.is_authenticated:
        _aggiorna_presenza(current_user, online=False)
    logout_user()
    session.clear()


def _sessione_valida():
    """Controlla il timeout di inattività: se scaduto chiude la sessione, altrimenti la rinnova."""
    ultima_attivita = session.get("ultima_attivita")
    ora_attuale = time.time()
    durata_sessione = current_app.config["PERMANENT_SESSION_LIFETIME"].total_seconds()

    if ultima_attivita and ora_attuale - ultima_attivita > durata_sessione:
        _chiudi_sessione()
        return False

    session["ultima_attivita"] = ora_attuale
    _aggiorna_presenza(current_user, online=True)
    return True


def _password_valida(password):
    """Verifica i 5 requisiti minimi di sicurezza della password."""
    min_len = current_app.config["AUTH_PASSWORD_MIN_LEN"]
    speciali = current_app.config["AUTH_PASSWORD_CARATTERI_SPECIALI"]
    return (
        len(password) >= min_len
        and any(c.isupper() for c in password)
        and any(c.islower() for c in password)
        and any(c.isdigit() for c in password)
        and any(c in speciali for c in password)
    )

# before_app_request è un hook di flask e viene eseguito prima di ogni richiesta
@auth.before_app_request
def controlla_inattivita():
    """Verifica la validità della sessione ad ogni richiesta (esclusi static e heartbeat)."""
    # Ignora i file statici e la route AJAX di heartbeat
    if request.endpoint in ("static", "auth.aggiorna_attivita"):
        return
    # Utente autenticato, ma sessione scaduta
    if current_user.is_authenticated and not _sessione_valida():
        flash("Sessione terminata per inattività.", "warning")
        return redirect(url_for("auth.login"))


@auth.route("/attivita", methods=["POST"])
def aggiorna_attivita():
    """Endpoint AJAX chiamato dal client per mantenere attiva la sessione."""
    if not current_user.is_authenticated or not _sessione_valida():
        return jsonify({"authenticated": False}), 401
    return jsonify({"authenticated": True})


@auth.route("/login", methods=["GET", "POST"])
def login():
    """Gestisce l'accesso degli utenti (GET form e POST autenticazione)."""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Inserisci email e password.", "error")
            return render_template("auth/login.html", email=email)

        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            if user.account_status != "active":
                flash("Account non ancora attivo!", "error")
                return render_template("auth/login.html", email=email)

            login_user(user)
            session.permanent = True
            session["ultima_attivita"] = time.time()
            _aggiorna_presenza(user, online=True)
            return redirect(url_for("main.dashboard"))

        flash("Email o password non corrette!", "error")
        return render_template("auth/login.html", email=email)

    return render_template("auth/login.html")


@auth.route("/logout")
def logout():
    """Chiude la sessione dell'utente e reindirizza al login."""
    _chiudi_sessione()
    flash("Hai effettuato il logout correttamente.", "success")
    return redirect(url_for("auth.login"))


@auth.route("/register", methods=["POST"])
def register():
    """Registra un nuovo utente in stato pending dopo la validazione dei dati."""
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    conferma_password = request.form.get("password-confirm", "")

    if not email.endswith(current_app.config["AUTH_EMAIL_DOMINIO"]):
        flash("Email non valida: utilizza il dominio previsto.", "error")
        return render_template("auth/login.html", email=email, modalita="register")

    if not _password_valida(password):
        flash("La password non rispetta tutti i requisiti richiesti.", "error")
        return render_template("auth/login.html", email=email, modalita="register")

    if password != conferma_password:
        flash("Le password non coincidono.", "error")
        return render_template("auth/login.html", email=email, modalita="register")

    if User.query.filter_by(email=email).first():
        flash("Questa email è già registrata.", "error")
        return render_template("auth/login.html", email=email, modalita="register")

    nuovo_utente = User(email=email, password_hash=generate_password_hash(password))
    db.session.add(nuovo_utente)
    db.session.commit()

    flash(
        "Registrazione completata! La tua richiesta è stata ricevuta. "
        "Il tuo account verrà verificato e approvato entro un massimo di 72 ore. "
        "Riceverai conferma via mail quando sarà attivo.",
        "success",
    )
    return redirect(url_for("auth.login"))
