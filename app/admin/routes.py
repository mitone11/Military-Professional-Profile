from datetime import date
from functools import wraps

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required

admin = Blueprint("admin", __name__, url_prefix="/admin")
from app.admin.services import (
    _costruisci_campi_aggiunta_admin,
    aggiorna_reggimento,
    aggiungi_voce_carriera_admin,
    crea_reggimento,
    elimina_elemento_catalogo,
    elimina_reggimento,
    ottieni_config_catalogo,
    ottieni_elementi_catalogo,
    ottieni_riepilogo_cataloghi,
    ottieni_riepilogo_dashboard_admin,
    ottieni_tutti_reggimenti,
    recupera_contesto_profilo_admin,
    recupera_dashboard_iscrizioni,
    recupera_pagina_iscrizioni,
    recupera_segnalazioni_admin,
    rifiuta_iscrizione_utente,
    salva_elemento_catalogo,
    salva_profilo_e_gestisci_iscrizione,
    valuta_segnalazione_admin,
)
from app.models.models import Regiment, db


def admin_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if current_user.role != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapped_view


# ==========================================
# DASHBOARD AMMINISTRATIVA
# ==========================================

@admin.route("/")
@login_required
@admin_required
def dashboard():
    riepilogo = ottieni_riepilogo_dashboard_admin()
    kpi_cards = [
        {"label": "Iscrizioni in attesa", "value": riepilogo["iscrizioni_in_attesa"], "sub": "Account da verificare", "cls": ""},
        {"label": "Segnalazioni carriera", "value": riepilogo["segnalazioni_in_attesa"], "sub": "In attesa di verifica", "cls": ""},
        {"label": "Utenti attivi", "value": riepilogo["utenti_attivi"], "sub": "Account approvati", "cls": "kpi-success"},
        {"label": "Utenti online", "value": riepilogo["utenti_online"], "sub": "Attivi negli ultimi 5 min", "cls": "kpi-online"},
    ]
    sezioni_dashboard = [
        {
            "url": url_for("admin.iscrizioni"),
            "icon": "🪪",
            "title": "Richieste di iscrizione",
            "desc": "Approva o rifiuta i nuovi account e popola profili e carriere del personale.",
        },
        {
            "url": url_for("admin.segnalazioni"),
            "icon": "📝",
            "title": "Segnalazioni carriera",
            "desc": "Esamina segnalazioni di errori o dati mancanti con gli allegati e aggiorna il profilo del militare.",
        },
        {
            "url": url_for("admin.reggimenti"),
            "icon": "🗺️",
            "title": "Modifica reggimenti",
            "desc": "Aggiungi, modifica e gestisci le informazioni, coordinate e simboli dei reggimenti.",
        },
        {
            "url": url_for("admin.cataloghi"),
            "icon": "📚",
            "title": "Cataloghi carriera",
            "desc": "Aggiungi e modifica incarichi, corsi, brevetti, qualifiche, onorificenze e gradi.",
        },
    ]
    return render_template("admin/dashboard.html", kpi_cards=kpi_cards, sezioni_dashboard=sezioni_dashboard)


# ==========================================
# SEZIONE 1: RICHIESTE DI ISCRIZIONE E PROFILI
# ==========================================

@admin.route("/iscrizioni", methods=["GET"])
@login_required
@admin_required
def iscrizioni():
    stato = (request.args.get("stato") or "pending").strip()
    ricerca = (request.args.get("q") or "").strip()
    pagina = request.args.get("page", 1, type=int)
    dati = recupera_dashboard_iscrizioni(stato_filtro=stato, q=ricerca, page=pagina)
    return render_template(
        "admin/iscrizioni.html",
        stato_filtro=dati["stato_filtro"],
        ricerca=dati["ricerca"],
        kpi=dati["kpi"],
        utenti=dati["utenti"],
        pagination=dati["pagination"],
        api_url=url_for("admin.api_iscrizioni"),
    )


@admin.route("/api/iscrizioni", methods=["GET"])
@login_required
@admin_required
def api_iscrizioni():
    stato = (request.args.get("stato") or "pending").strip()
    ricerca = (request.args.get("q") or "").strip()
    pagina = request.args.get("page", 1, type=int)
    stato_valido, risultati, pagination = recupera_pagina_iscrizioni(
        stato_filtro=stato,
        q=ricerca,
        page=pagina,
    )
    return jsonify({
        "stato": stato_valido,
        "results": risultati,
        "pagination": pagination,
    })


@admin.route("/iscrizioni/<int:user_id>", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
@login_required
@admin_required
def gestisci_iscrizione(user_id):
    if request.method == "DELETE":
        try:
            utente = rifiuta_iscrizione_utente(user_id)
            return jsonify({"ok": True, "user_id": utente.id, "account_status": utente.account_status})
        except ValueError as errore:
            return jsonify({"error": str(errore)}), 400

    contesto = recupera_contesto_profilo_admin(user_id)
    if contesto is None:
        abort(404)

    if request.method in ("PUT", "PATCH"):
        payload = request.get_json(silent=True) or request.form
        azione = (payload.get("action") or "save").strip()
        try:
            utente = salva_profilo_e_gestisci_iscrizione(
                user_id,
                payload,
                azione=azione,
                files=request.files,
                static_folder=current_app.static_folder,
            )
            return jsonify({"ok": True, "user_id": utente.id, "account_status": utente.account_status})
        except ValueError as errore:
            return jsonify({"error": str(errore)}), 400

    if request.method == "POST":
        azione = (request.form.get("action") or "approve").strip()
        try:
            utente = salva_profilo_e_gestisci_iscrizione(
                user_id,
                request.form,
                azione=azione,
                files=request.files,
                static_folder=current_app.static_folder,
            )
            if azione == "approve":
                flash(
                    f"Iscrizione approvata: account {utente.email} attivato.",
                    "success",
                )
            else:
                flash(f"Profilo di {utente.email} aggiornato correttamente.", "success")
            return redirect(url_for("admin.iscrizioni"))

        except ValueError as errore:
            flash(str(errore), "error")
            return redirect(url_for("admin.gestisci_iscrizione", user_id=user_id))
        except Exception:
            db.session.rollback()
            current_app.logger.exception("Errore durante la gestione dell'iscrizione #%s", user_id)
            flash("Errore durante il salvataggio del profilo.", "error")
            return redirect(url_for("admin.gestisci_iscrizione", user_id=user_id))

    oggi = date.today()
    return render_template(
        "admin/gestisci_iscrizione.html",
        utente=contesto["utente"],
        profile=contesto["profile"],
        gradi=contesto["gradi"],
        reggimenti=contesto["reggimenti"],
        campi_aggiunta=contesto["campi_aggiunta"],
        carriera_esistente=contesto["carriera_esistente"],
        today=oggi.isoformat(),
        min_date=date(oggi.year - 65, oggi.month, oggi.day).isoformat(),
    )


@admin.route("/api/iscrizioni/<int:user_id>/carriera", methods=["POST"])
@login_required
@admin_required
def api_aggiungi_carriera(user_id):
    """Aggiunge una singola voce di carriera a una sezione del profilo."""
    try:
        payload = request.get_json(silent=True) or request.form
        risultato = aggiungi_voce_carriera_admin(user_id, payload)
        return jsonify({
            "ok": True,
            "sezione": risultato["sezione"],
            "descrizione": risultato["descrizione"],
        })
    except ValueError as errore:
        return jsonify({"error": str(errore)}), 400
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Errore aggiunta carriera #%s", user_id)
        return jsonify({"error": "Errore durante il salvataggio della voce."}), 500


@admin.route("/iscrizioni/<int:user_id>/rifiuta", methods=["POST"])
@login_required
@admin_required
def rifiuta_iscrizione(user_id):
    try:
        utente = rifiuta_iscrizione_utente(user_id)
        flash(f"Account di {utente.email} spostato tra i rifiutati/disattivati.", "success")
    except ValueError as errore:
        flash(str(errore), "error")
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Errore durante il rifiuto dell'iscrizione #%s", user_id)
        flash("Errore durante il rifiuto della richiesta.", "error")
    return redirect(url_for("admin.iscrizioni"))


# ==========================================
# SEZIONE 2: SEGNALAZIONI CARRIERA
# ==========================================

@admin.route("/segnalazioni", methods=["GET"])
@login_required
@admin_required
def segnalazioni():
    stato = (request.args.get("stato") or "in_attesa").strip()
    dati = recupera_segnalazioni_admin(stato_filtro=stato)
    oggi = date.today()
    return render_template(
        "admin/segnalazioni.html",
        stato_filtro=dati["stato_filtro"],
        kpi=dati["kpi"],
        segnalazioni=dati["segnalazioni"],
        campi_aggiunta=_costruisci_campi_aggiunta_admin(),
        min_date=date(oggi.year - 65, oggi.month, oggi.day).isoformat(),
    )


@admin.route("/segnalazioni/<int:report_id>/valuta", methods=["POST"])
@login_required
@admin_required
def valuta_segnalazione(report_id):
    decisione = (request.form.get("decision") or "").strip()
    admin_notes = request.form.get("admin_notes", "")

    try:
        valuta_segnalazione_admin(
            report_id,
            decisione,
            admin_notes,
            current_user.id,
        )
        if decisione == "approve":
            flash("Segnalazione confermata.", "success")
        else:
            flash("Segnalazione rifiutata con motivazione inviata all'utente.", "success")
    except ValueError as errore:
        flash(str(errore), "error")
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Errore valutazione segnalazione #%s", report_id)
        flash("Errore durante la valutazione della segnalazione.", "error")

    return redirect(url_for("admin.segnalazioni"))


# ==========================================
# SEZIONE 4: GESTIONE CATALOGHI (TUTTI I CATALOGHI)
# ==========================================

@admin.route("/cataloghi", methods=["GET"])
@login_required
@admin_required
def cataloghi():
    elenco = ottieni_riepilogo_cataloghi()
    return render_template(
        "admin/cataloghi.html",
        cataloghi=elenco,
    )


@admin.route("/cataloghi/<categoria>", methods=["GET"])
@login_required
@admin_required
def lista_catalogo(categoria):
    cfg = ottieni_config_catalogo(categoria)
    if cfg is None:
        abort(404)
    elementi = ottieni_elementi_catalogo(categoria)
    return render_template(
        "admin/catalogo_lista.html",
        categoria=categoria,
        cfg=cfg,
        elementi=elementi,
    )


@admin.route("/cataloghi/<categoria>/nuovo", methods=["GET", "POST"])
@login_required
@admin_required
def nuovo_elemento_catalogo(categoria):
    cfg = ottieni_config_catalogo(categoria)
    if cfg is None:
        abort(404)

    if request.method == "POST":
        try:
            salva_elemento_catalogo(
                categoria,
                request.form,
                files=request.files,
                static_folder=current_app.static_folder,
            )
            flash(f"Nuovo elemento aggiunto a {cfg['titolo']}.", "success")
            return redirect(url_for("admin.lista_catalogo", categoria=categoria))
        except ValueError as errore:
            flash(str(errore), "error")
            return redirect(url_for("admin.nuovo_elemento_catalogo", categoria=categoria))
        except Exception:
            db.session.rollback()
            current_app.logger.exception("Errore creazione elemento catalogo %s", categoria)
            flash("Errore durante il salvataggio.", "error")
            return redirect(url_for("admin.nuovo_elemento_catalogo", categoria=categoria))

    return render_template(
        "admin/catalogo_form.html",
        categoria=categoria,
        cfg=cfg,
        elemento=None,
    )


@admin.route("/cataloghi/<categoria>/<int:item_id>/modifica", methods=["GET", "POST"])
@login_required
@admin_required
def modifica_elemento_catalogo(categoria, item_id):
    cfg = ottieni_config_catalogo(categoria)
    if cfg is None:
        abort(404)

    elemento = cfg["modello"].query.filter_by(id=item_id).first_or_404()

    if request.method == "POST":
        try:
            salva_elemento_catalogo(
                categoria,
                request.form,
                item_id=item_id,
                files=request.files,
                static_folder=current_app.static_folder,
            )
            flash(f"Elemento aggiornato in {cfg['titolo']}.", "success")
            return redirect(url_for("admin.lista_catalogo", categoria=categoria))
        except ValueError as errore:
            flash(str(errore), "error")
            return redirect(url_for("admin.modifica_elemento_catalogo", categoria=categoria, item_id=item_id))
        except Exception:
            db.session.rollback()
            current_app.logger.exception("Errore aggiornamento catalogo %s #%s", categoria, item_id)
            flash("Errore durante il salvataggio.", "error")
            return redirect(url_for("admin.modifica_elemento_catalogo", categoria=categoria, item_id=item_id))

    return render_template(
        "admin/catalogo_form.html",
        categoria=categoria,
        cfg=cfg,
        elemento=elemento,
    )


@admin.route("/cataloghi/<categoria>/<int:item_id>/elimina", methods=["POST"])
@login_required
@admin_required
def elimina_catalogo(categoria, item_id):
    cfg = ottieni_config_catalogo(categoria)
    if cfg is None:
        abort(404)

    try:
        elimina_elemento_catalogo(categoria, item_id)
        flash("Elemento eliminato correttamente dal catalogo.", "success")
    except ValueError as errore:
        flash(str(errore), "error")
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Errore eliminazione catalogo %s #%s", categoria, item_id)
        flash("Errore durante l'eliminazione dell'elemento.", "error")

    return redirect(url_for("admin.lista_catalogo", categoria=categoria))


# ==========================================
# REGGIMENTI (ESISTENTE, MANTENUTO E PROTETTO)
# ==========================================

@admin.route("/reggimenti")
@login_required
@admin_required
def reggimenti():
    reggimenti_elenco = ottieni_tutti_reggimenti()
    return render_template(
        "admin/reggimenti.html",
        reggimenti=reggimenti_elenco,
    )


@admin.route("/reggimenti/nuovo", methods=["GET", "POST"])
@login_required
@admin_required
def nuovo_reggimento():
    if request.method == "POST":
        try:
            crea_reggimento(
                request.form,
                files=request.files,
                static_folder=current_app.static_folder,
            )
            flash("Reggimento aggiunto correttamente.", "success")
            return redirect(url_for("admin.reggimenti"))
        except ValueError as errore:
            flash(str(errore), "error")
            return redirect(url_for("admin.nuovo_reggimento"))

    return render_template("admin/reggimento_form.html", reggimento=None)


@admin.route("/reggimenti/<int:regiment_id>/modifica", methods=["GET", "POST"])
@login_required
@admin_required
def modifica_reggimento(regiment_id):
    reggimento = Regiment.query.filter_by(id=regiment_id).first_or_404()

    if request.method == "POST":
        try:
            aggiorna_reggimento(
                reggimento,
                request.form,
                request.files,
                current_app.static_folder,
            )
            flash("Reggimento aggiornato correttamente.", "success")
            return redirect(url_for("admin.reggimenti"))
        except ValueError as errore:
            flash(str(errore), "error")
            return redirect(url_for("admin.modifica_reggimento", regiment_id=reggimento.id))
        except Exception:
            flash("Errore durante il salvataggio.", "error")
            raise

    return render_template("admin/reggimento_form.html", reggimento=reggimento)


@admin.route("/reggimenti/<int:regiment_id>/elimina", methods=["POST"])
@login_required
@admin_required
def elimina_reggimento_route(regiment_id):
    try:
        elimina_reggimento(regiment_id)
        flash("Reggimento eliminato correttamente.", "success")
    except ValueError as errore:
        flash(str(errore), "error")
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Errore eliminazione reggimento #%s", regiment_id)
        flash("Errore durante l'eliminazione del reggimento.", "error")

    return redirect(url_for("admin.reggimenti"))
