# Blueprint Flask per la visualizzazione carriera e le segnalazioni utente.

from flask import Blueprint, current_app, flash, jsonify, redirect, render_template, request, send_file, session, url_for
from flask_login import current_user, login_required

from app.models.models import Profile, db
from .servizi_allegati import autorizza_e_risolvi_allegato
from .services import (
    TIPI_SEGNALAZIONE,
    recupera_sezioni_carriera,
    recupera_segnalazioni_utente,
    salva_segnalazione,
)

career = Blueprint("career", __name__)


@career.route("/carriera/<int:profile_id>")
@login_required
def profile_career(profile_id):
    """Mostra la carriera di un militare in sola lettura."""
    profilo = Profile.query.filter_by(id=profile_id).first_or_404()

    return render_template(
        "career/career.html",
        profile=profilo,
        sezioni=recupera_sezioni_carriera(profilo),
        pagina_precedente="main.dashboard",
        nome_pagina_precedente="Dashboard",
    )


@career.route("/mia-carriera")
@login_required
def personal():
    """Mostra la carriera personale con la possibilità di inviare una segnalazione."""
    profilo = Profile.query.filter_by(user_id=current_user.id).first_or_404()
    return render_template(
        "career/career_personal.html",
        profile=profilo,
        sezioni=recupera_sezioni_carriera(profilo),
        pagina_precedente="main.dashboard",
        nome_pagina_precedente="Dashboard",
        tipi_segnalazione=TIPI_SEGNALAZIONE,
        max_allegati=current_app.config["CAREER_MAX_ALLEGATI"],
    )


@career.route("/api/mia-carriera/voci")
@login_required
def api_voci_sezione():
    """Restituisce in JSON le voci presenti nella sezione richiesta dell'utente."""
    profilo = Profile.query.filter_by(user_id=current_user.id).first_or_404()
    sezione = (request.args.get("sezione") or "").strip()
    if sezione not in current_app.config["CAREER_SEZIONI_VALIDE"]:
        return jsonify({"error": "Sezione non valida."}), 400
    voci = recupera_sezioni_carriera(profilo).get(sezione, [])
    return jsonify({"voci": voci})


@career.route("/mia-carriera/segnala", methods=["POST"])
@login_required
def segnala():
    """Salva una segnalazione di errore o dato mancante e reindirizza alla conferma."""
    profilo = Profile.query.filter_by(user_id=current_user.id).first_or_404()
    try:
        report = salva_segnalazione(
            request.form,
            request.files.getlist("attachments"),
            profilo,
        )
        session["ultima_segnalazione_id"] = report.id
        return redirect(url_for("main.career.conferma_invio"))
    except ValueError as errore:
        db.session.rollback()
        flash(str(errore), "error")
        return redirect(url_for("main.career.personal"))
    except Exception:
        db.session.rollback()
        flash("Si è verificato un errore durante l'invio della segnalazione.", "error")
        return redirect(url_for("main.career.personal"))


@career.route("/proposte-inviate")
@login_required
def conferma_invio():
    """Mostra la pagina di conferma solo subito dopo l'invio di una segnalazione."""
    Profile.query.filter_by(user_id=current_user.id).first_or_404()
    report_id = session.pop("ultima_segnalazione_id", None)
    if report_id is None:
        return redirect(url_for("main.career.personal"))
    return render_template("career/career_sent_confirmation.html", report_id=report_id)


@career.route("/richieste")
@login_required
def richieste():
    """Mostra lo storico delle segnalazioni inviate dall'utente."""
    profilo = Profile.query.filter_by(user_id=current_user.id).first_or_404()
    in_attesa, confermate, rifiutate = recupera_segnalazioni_utente(profilo)
    return render_template(
        "career/career_richieste.html",
        profile=profilo,
        sezioni={},
        pagina_precedente="main.career.personal",
        nome_pagina_precedente="la tua carriera",
        in_attesa=in_attesa,
        confermate=confermate,
        rifiutate=rifiutate,
    )


@career.route("/allegati/<int:attachment_id>")
@login_required
def scarica_allegato(attachment_id):
    """Consente al proprietario o a un amministratore di aprire un allegato."""
    allegato, percorso_file, mimetype = autorizza_e_risolvi_allegato(
        attachment_id, current_user
    )
    return send_file(
        percorso_file,
        mimetype=mimetype,
        as_attachment=False,
        download_name=allegato.nome_originale,
    )
