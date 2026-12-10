from flask import Blueprint, render_template, url_for
from flask_login import login_required, current_user
from app.models.models import User

# Blueprint dedicato alle funzionalità principali dell'applicazione
main = Blueprint("main", __name__, url_prefix="/")


@main.route("/")
@login_required
def dashboard():
    """Mostra la dashboard principale con le sezioni accessibili all'utente."""
    sezioni = [
        {
            "titolo": "Visualizza la tua carriera",
            "emoji": "📋",
            "descrizione": "Visualizza/modifica il tuo curriculum professionale.",
            "url": url_for("main.career.personal"),
        },
        {
            "titolo": "Cerca carriere",
            "emoji": "🔎",
            "descrizione": "Consulta i profili professionali degli altri militari.",
            "url": url_for("main.search.cerca_profili"),
        },
        {
            "titolo": "Mappa dei reggimenti",
            "emoji": "🗺️",
            "descrizione": "Esplora la distribuzione dei reggimenti sul territorio italiano.",
            "url": url_for("main.regiments.mappa_reggimenti"),
        },
        {
            "titolo": "Guida alle uniformi",
            "emoji": "🎖️",
            "descrizione": "Scopri uniformi, gradi e mostreggiature.",
            "url": url_for("main.uniforms.uniformi"),
        },
    ]
    if current_user.role == "admin":
        sezioni.append({
            "titolo": "Pannello amministrativo",
            "emoji": "⚙️",
            "descrizione": "Gestisci i dati della piattaforma MPP.",
            "url": url_for("admin.dashboard"),
        })
    utenti_attivi = User.query.filter_by(
        role="user",
        account_status="active"
    ).count()
    return render_template(
        "main/dashboard.html",
        utenti_attivi=utenti_attivi,
        sezioni=sezioni,
    )
