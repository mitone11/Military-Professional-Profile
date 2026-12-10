from flask import Blueprint, jsonify, render_template, url_for
from flask_login import login_required
from app.models.models import User, Regiment
from app.main.regiments.services import ottieni_reggimenti_mappa

regiments = Blueprint("regiments", __name__)


@regiments.route("/reggimenti/")
@login_required
def mappa_reggimenti():
    """Mostra la pagina della mappa interattiva dei reggimenti."""
    utenti_attivi = User.query.filter_by(
        role="user",
        account_status="active"
    ).count()

    return render_template(
        "regiments/regiments.html",
        utenti_attivi=utenti_attivi,
        api_regiments_url=url_for(".api_reggimenti"),
    )


@regiments.route("/api/reggimenti")
@login_required
def api_reggimenti():
    """Restituisce in JSON i reggimenti geolocalizzati per la mappa."""
    return jsonify(ottieni_reggimenti_mappa())


@regiments.route("/reggimenti/<int:reggimento_id>")
@login_required
def dettaglio_reggimento(reggimento_id):
    """Mostra la scheda di dettaglio del singolo reggimento."""
    reggimento = Regiment.query.filter_by(id=reggimento_id).first_or_404()

    return render_template(
        "regiments/regiment.html",
        reggimento=reggimento,
    )
