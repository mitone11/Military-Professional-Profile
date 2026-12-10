"""Configurazione centralizzata dell'applicazione MPP."""

from datetime import timedelta
import os
from pathlib import Path


def _carica_file_env(percorso_env=None):
    """Carica le variabili da .env in os.environ senza dipendenze esterne."""
    path = Path(percorso_env) if percorso_env else Path(__file__).resolve().parent.parent / ".env"
    if not path.is_file():
        return
    for riga in path.read_text(encoding="utf-8").splitlines():
        riga = riga.strip()
        if not riga or riga.startswith("#") or "=" not in riga:
            continue
        chiave, valore = riga.split("=", 1)
        chiave = chiave.strip()
        valore = valore.strip().strip('"').strip("'")
        if chiave:
            os.environ.setdefault(chiave, valore)


def _env_bool(chiave, default):
    valore = os.environ.get(chiave)
    if valore is None:
        return default
    return valore.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(chiave, default):
    valore = os.environ.get(chiave)
    if valore is None or not valore.strip():
        return default
    try:
        return int(valore.strip())
    except ValueError:
        return default


_carica_file_env()


class Config:
    """Impostazioni di default e costanti applicative accessibili via app.config."""

    # Database e sicurezza sessione (sovrascrivibili tramite .env, ambiente o create_app(config=...))
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///mpp.db")
    SECRET_KEY = (
        os.environ.get("SECRET_KEY")
        or os.environ.get("MPP_SECRET_KEY")
        or "dev-only-secret-key-change-in-production"
    )
    PERMANENT_SESSION_LIFETIME = timedelta(
        minutes=_env_int("PERMANENT_SESSION_LIFETIME_MINUTES", 15)
    )
    AUTO_CREATE_DB = _env_bool("AUTO_CREATE_DB", True)

    # Autenticazione e presenza
    AUTH_INTERVALLO_SYNC_PRESENZA = _env_int("AUTH_INTERVALLO_SYNC_PRESENZA", 30)
    AUTH_PASSWORD_MIN_LEN = _env_int("AUTH_PASSWORD_MIN_LEN", 8)
    AUTH_PASSWORD_CARATTERI_SPECIALI = os.environ.get(
        "AUTH_PASSWORD_CARATTERI_SPECIALI", "!?%$*#"
    )
    AUTH_EMAIL_DOMINIO = os.environ.get("AUTH_EMAIL_DOMINIO", "@esercito.difesa.it")

    # Carriera e upload allegati
    MAX_CONTENT_LENGTH = _env_int("MAX_CONTENT_LENGTH_MB", 50) * 1024 * 1024
    CAREER_MAX_FILE_SIZE = _env_int("CAREER_MAX_FILE_SIZE_MB", 10) * 1024 * 1024
    CAREER_ALLOWED_EXTENSIONS = {"pdf", "jpg", "jpeg", "png"}
    CAREER_MAX_ALLEGATI = _env_int("CAREER_MAX_ALLEGATI", 3)
    CAREER_REPORT_MAX_LEN = _env_int("CAREER_REPORT_MAX_LEN", 1000)
    CAREER_SEZIONI_VALIDE = (
        "Incarichi",
        "Corsi",
        "Brevetti e qualifiche",
        "Onorificenze",
    )

    # Ricerca profili e pannello amministrativo
    SEARCH_PROFILI_PER_PAGINA = _env_int("SEARCH_PROFILI_PER_PAGINA", 51)
    ADMIN_FINESTRA_ONLINE_MINUTI = _env_int("ADMIN_FINESTRA_ONLINE_MINUTI", 5)
    ADMIN_UTENTI_PER_PAGINA = _env_int("ADMIN_UTENTI_PER_PAGINA", 20)
