# Servizi admin per dashboard, presenza online, iscrizioni e profili militari.

from datetime import date, datetime, timedelta, timezone

from flask import current_app, url_for
from sqlalchemy import or_
from sqlalchemy.orm import joinedload

from app.main.uniforms.routes import salva_foto_profilo

from app.main.career.services import (
    descrivi_corso_utente,
    descrivi_incarico_utente,
    descrivi_onorificenza_utente,
    descrivi_qualifica_utente,
    formatta_data_ora,
    recupera_opzioni_aggiunta,
)
from app.models.models import (
    CareerReport,
    Profile,
    ProfileAssignment,
    ProfileCourse,
    ProfileHonor,
    ProfileQualification,
    Rank,
    Regiment,
    User,
    db,
)


def conta_utenti_online():
    minuti = current_app.config["ADMIN_FINESTRA_ONLINE_MINUTI"]
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
    soglia = now_utc - timedelta(minutes=minuti)
    return (
        User.query
        .filter(
            User.account_status == "active",
            User.last_seen_at.isnot(None),
            User.last_seen_at >= soglia,
        )
        .count()
    )


def ottieni_riepilogo_dashboard_admin():
    return {
        "iscrizioni_in_attesa": User.query.filter_by(account_status="pending").count(),
        "segnalazioni_in_attesa": CareerReport.query.filter_by(status="in_attesa").count(),
        "utenti_attivi": User.query.filter_by(account_status="active").count(),
        "utenti_online": conta_utenti_online(),
    }


def recupera_kpi_iscrizioni():
    """Conta gli utenti non-admin per stato direttamente sul DB."""
    base = User.query.filter(User.role != "admin")
    return {
        "in_attesa": base.filter(User.account_status == "pending").count(),
        "attivi": base.filter(User.account_status == "active").count(),
        "rifiutati": base.filter(User.account_status == "rejected").count(),
    }


def recupera_pagina_iscrizioni(stato_filtro="pending", q="", page=1):
    """Restituisce una pagina di utenti filtrati per stato e ricerca, con paginazione."""
    per_page = current_app.config["ADMIN_UTENTI_PER_PAGINA"]
    if stato_filtro not in {"pending", "active", "rejected", "all"}:
        stato_filtro = "pending"
    if page < 1:
        page = 1

    query = (
        User.query
        .outerjoin(User.profile)
        .options(
            joinedload(User.profile).joinedload(Profile.rank),
            joinedload(User.profile).joinedload(Profile.regiment),
        )
        .filter(User.role != "admin")
    )
    if stato_filtro != "all":
        query = query.filter(User.account_status == stato_filtro)

    for parola in (q or "").split():
        valore = f"%{parola}%"
        query = query.filter(
            or_(
                User.email.ilike(valore),
                Profile.nome.ilike(valore),
                Profile.cognome.ilike(valore),
            )
        )

    if stato_filtro == "pending":
        query = query.order_by(User.created_at.asc(), User.id.asc())
    else:
        query = query.order_by(User.created_at.desc(), User.id.desc())

    pag = query.paginate(page=page, per_page=per_page, error_out=False)

    risultati = []
    for u in pag.items:
        p = u.profile
        nome_completo = " ".join(x for x in (p.nome, p.cognome) if x).strip() if p else ""
        risultati.append({
            "id": u.id,
            "email": u.email,
            "account_status": u.account_status,
            "nome_completo": nome_completo,
            "grado": p.rank.nome if p and p.rank else "",
            "created_at_str": formatta_data_ora(u.created_at),
            "manage_url": url_for("admin.gestisci_iscrizione", user_id=u.id),
            "reject_url": url_for("admin.rifiuta_iscrizione", user_id=u.id),
        })

    pagination = {
        "page": pag.page,
        "per_page": pag.per_page,
        "total": pag.total,
        "pages": pag.pages,
        "has_next": pag.has_next,
        "has_prev": pag.has_prev,
        "next_num": pag.next_num,
        "prev_num": pag.prev_num,
    }
    return stato_filtro, risultati, pagination


def recupera_dashboard_iscrizioni(stato_filtro="pending", q="", page=1):
    """Restituisce KPI, prima pagina utenti e metadati di paginazione."""
    stato, risultati, pagination = recupera_pagina_iscrizioni(stato_filtro=stato_filtro, q=q, page=page)
    return {
        "stato_filtro": stato,
        "ricerca": q,
        "kpi": recupera_kpi_iscrizioni(),
        "utenti": risultati,
        "pagination": pagination,
    }


def _parse_data_campo(valore_raw, solo_mese=False):
    valore = (valore_raw or "").strip()
    if not valore:
        return None
    if solo_mese and len(valore) == 7:
        valore = f"{valore}-01"
    return date.fromisoformat(valore)


def _costruisci_campi_aggiunta_admin():
    """Costruisce la struttura campi usata dal form admin di gestione iscrizione/profilo."""
    cataloghi = recupera_opzioni_aggiunta()
    return {
        "Incarichi": {
            "campi": [
                {"nome": "assignment_id", "etichetta": "Incarico", "tipo": "select", "obbligatorio": True,
                 "opzioni": cataloghi["incarichi"]},
                {"nome": "regiment_id", "etichetta": "Reggimento", "tipo": "select", "obbligatorio": True,
                 "opzioni": cataloghi["reggimenti"]},
                {"nome": "data_inizio", "etichetta": "Data inizio", "tipo": "date", "obbligatorio": True},
                {"nome": "data_fine", "etichetta": "Data fine", "tipo": "date", "obbligatorio": False},
            ]
        },
        "Corsi": {
            "campi": [
                {"nome": "course_id", "etichetta": "Corso", "tipo": "select", "obbligatorio": True,
                 "opzioni": cataloghi["corsi"]},
                {"nome": "data_inizio", "etichetta": "Data inizio", "tipo": "date", "obbligatorio": True},
                {"nome": "data_fine", "etichetta": "Data fine", "tipo": "date", "obbligatorio": False},
            ]
        },
        "Brevetti e qualifiche": {
            "campi": [
                {"nome": "qualification_id", "etichetta": "Qualifica", "tipo": "select", "obbligatorio": True,
                 "opzioni": cataloghi["qualifiche"]},
                {"nome": "data_conseguimento", "etichetta": "Data conseguimento", "tipo": "date", "obbligatorio": True},
                {"nome": "ente_rilasciante", "etichetta": "Ente rilasciante", "tipo": "text", "obbligatorio": False},
            ]
        },
        "Onorificenze": {
            "campi": [
                {"nome": "honor_id", "etichetta": "Onorificenza", "tipo": "select", "obbligatorio": True,
                 "opzioni": cataloghi["onorificenze"]},
                {"nome": "data_conferimento", "etichetta": "Data conferimento", "tipo": "date", "obbligatorio": True},
                {"nome": "motivazione", "etichetta": "Motivazione", "tipo": "textarea", "obbligatorio": False},
            ]
        },
    }


def _leggi_testo(dati, chiave):
    """Estrae un valore da form o JSON convertendolo in stringa normalizzata."""
    valore = dati.get(chiave)
    if valore is None:
        return ""
    return str(valore).strip()


def _valida_id_catalogo(dati, chiave, etichetta, opzioni_campo):
    try:
        val = int(_leggi_testo(dati, chiave))
    except ValueError:
        raise ValueError(f"{etichetta} non valido.")
    if val not in {o["id"] for o in opzioni_campo}:
        raise ValueError(f"{etichetta} non esistente.")
    return val


def _valida_dati_aggiunta_admin(sezione, dati, opzioni):
    """Valida i campi di una nuova voce carriera inserita dall'amministratore."""
    campi_mappa = {c["nome"]: c for c in opzioni[sezione]["campi"]}
    try:
        if sezione == "Incarichi":
            data_inizio = _parse_data_campo(dati.get("data_inizio"), solo_mese=True)
            if data_inizio is None:
                return False, None, "Data inizio obbligatoria."
            data_fine = None if dati.get("in_corso") else _parse_data_campo(dati.get("data_fine"), solo_mese=True)
            if data_fine and data_fine < data_inizio:
                return False, None, "La data fine non può precedere la data inizio."
            return True, {
                "assignment_id": _valida_id_catalogo(dati, "assignment_id", "Incarico",
                                                     campi_mappa["assignment_id"]["opzioni"]),
                "regiment_id": _valida_id_catalogo(dati, "regiment_id", "Reggimento",
                                                   campi_mappa["regiment_id"]["opzioni"]),
                "data_inizio": data_inizio,
                "data_fine": data_fine,
            }, None

        if sezione == "Corsi":
            data_inizio = _parse_data_campo(dati.get("data_inizio"), solo_mese=True)
            if data_inizio is None:
                return False, None, "Data inizio obbligatoria."
            data_fine = None if dati.get("in_corso") else _parse_data_campo(dati.get("data_fine"), solo_mese=True)
            if data_fine and data_fine < data_inizio:
                return False, None, "La data fine non può precedere la data inizio."
            return True, {
                "course_id": _valida_id_catalogo(dati, "course_id", "Corso", campi_mappa["course_id"]["opzioni"]),
                "data_inizio": data_inizio,
                "data_fine": data_fine,
            }, None

        if sezione == "Brevetti e qualifiche":
            data_conseguimento = _parse_data_campo(dati.get("data_conseguimento"))
            if data_conseguimento is None:
                return False, None, "Data conseguimento obbligatoria."
            return True, {
                "qualification_id": _valida_id_catalogo(dati, "qualification_id", "Qualifica",
                                                        campi_mappa["qualification_id"]["opzioni"]),
                "data_conseguimento": data_conseguimento,
                "ente_rilasciante": (dati.get("ente_rilasciante") or "").strip() or None,
            }, None

        if sezione == "Onorificenze":
            data_conferimento = _parse_data_campo(dati.get("data_conferimento"))
            if data_conferimento is None:
                return False, None, "Data conferimento obbligatoria."
            return True, {
                "honor_id": _valida_id_catalogo(dati, "honor_id", "Onorificenza", campi_mappa["honor_id"]["opzioni"]),
                "data_conferimento": data_conferimento,
                "motivazione": (dati.get("motivazione") or "").strip() or None,
            }, None
    except ValueError as err:
        return False, None, str(err)

    return False, None, "Sezione non valida."


def _aggiungi_elemento_carriera_da_dati(profile_id, sezione, dati_puliti):
    """Inserisce un record ufficiale nella carriera del militare a partire da dati validati."""
    if sezione == "Incarichi":
        rec = ProfileAssignment(profile_id=profile_id, **dati_puliti)
    elif sezione == "Corsi":
        rec = ProfileCourse(profile_id=profile_id, **dati_puliti)
    elif sezione == "Brevetti e qualifiche":
        rec = ProfileQualification(profile_id=profile_id, **dati_puliti)
    elif sezione == "Onorificenze":
        rec = ProfileHonor(profile_id=profile_id, **dati_puliti)
    else:
        return None
    db.session.add(rec)
    db.session.flush()
    return rec


def recupera_contesto_profilo_admin(user_id):
    utente = (
        User.query
        .options(
            joinedload(User.profile).joinedload(Profile.rank),
            joinedload(User.profile).joinedload(Profile.regiment),
        )
        .filter_by(id=user_id)
        .first()
    )
    if utente is None:
        return None

    gradi = Rank.query.order_by(Rank.ordine.asc(), Rank.nome.asc()).all()
    reggimenti = Regiment.query.order_by(Regiment.nome.asc()).all()
    campi_aggiunta = _costruisci_campi_aggiunta_admin()

    carriera_esistente = {
        "Incarichi": [],
        "Corsi": [],
        "Brevetti e qualifiche": [],
        "Onorificenze": [],
    }
    if utente.profile is not None:
        p = utente.profile
        carriera_esistente["Incarichi"] = [descrivi_incarico_utente(x) for x in p.profile_assignments]
        carriera_esistente["Corsi"] = [descrivi_corso_utente(x) for x in p.profile_courses]
        carriera_esistente["Brevetti e qualifiche"] = [descrivi_qualifica_utente(x) for x in p.profile_qualifications]
        carriera_esistente["Onorificenze"] = [descrivi_onorificenza_utente(x) for x in p.profile_honors]

    return {
        "utente": utente,
        "profile": utente.profile,
        "gradi": gradi,
        "reggimenti": reggimenti,
        "campi_aggiunta": campi_aggiunta,
        "carriera_esistente": carriera_esistente,
    }


def rifiuta_iscrizione_utente(user_id):
    utente = User.query.filter_by(id=user_id).first()
    if utente is None:
        raise ValueError("Utente non trovato.")
    if utente.role == "admin":
        raise ValueError("Non puoi modificare lo stato di un amministratore da questa sezione.")

    utente.account_status = "rejected"
    db.session.commit()
    return utente


def salva_profilo_e_gestisci_iscrizione(user_id, form, azione="approve", files=None, static_folder=None):
    """Salva/aggiorna i dati anagrafici e la foto del militare."""
    utente = User.query.filter_by(id=user_id).first()
    if utente is None:
        raise ValueError("Utente non trovato.")
    if utente.role == "admin":
        raise ValueError("Non puoi modificare un amministratore da questa sezione.")

    nome = _leggi_testo(form, "nome")
    cognome = _leggi_testo(form, "cognome")
    if not nome or not cognome:
        raise ValueError("Nome e cognome sono obbligatori per attivare il profilo.")

    data_nascita_raw = _leggi_testo(form, "data_nascita")
    data_nascita = None
    if data_nascita_raw:
        try:
            data_nascita = date.fromisoformat(data_nascita_raw)
        except ValueError:
            raise ValueError("Data di nascita non valida (usa formato YYYY-MM-DD).")

    rank_id = None
    rank_raw = _leggi_testo(form, "rank_id")
    if rank_raw:
        try:
            rank_id = int(rank_raw)
        except ValueError:
            raise ValueError("Grado selezionato non valido.")
        if Rank.query.filter_by(id=rank_id).first() is None:
            raise ValueError("Grado selezionato non esistente.")

    regiment_id = None
    reg_raw = _leggi_testo(form, "regiment_id")
    if reg_raw:
        try:
            regiment_id = int(reg_raw)
        except ValueError:
            raise ValueError("Reggimento selezionato non valido.")
        if Regiment.query.filter_by(id=regiment_id).first() is None:
            raise ValueError("Reggimento selezionato non esistente.")

    foto_file = files.get("foto_file") if files else None

    try:
        profile = Profile.query.filter_by(user_id=utente.id).first()
        if profile is None:
            profile = Profile(user_id=utente.id)
            db.session.add(profile)
            db.session.flush()

        profile.nome = nome
        profile.cognome = cognome
        profile.data_nascita = data_nascita
        profile.rank_id = rank_id
        profile.regiment_id = regiment_id
        if foto_file and foto_file.filename and static_folder:
            profile.foto = salva_foto_profilo(foto_file, profile.id, static_folder)
        elif form.get("rimuovi_foto") == "on":
            profile.foto = None

        if azione == "approve":
            utente.account_status = "active"
            if utente.email_verified_at is None:
                utente.email_verified_at = datetime.now(timezone.utc)

        db.session.commit()
        return utente
    except Exception:
        db.session.rollback()
        raise


def aggiungi_voce_carriera_admin(user_id, form):
    """Valida e salva una singola voce di carriera per l'utente indicato."""
    utente = User.query.filter_by(id=user_id).first()
    if utente is None:
        raise ValueError("Utente non trovato.")
    if utente.role == "admin":
        raise ValueError("Non puoi modificare un amministratore da questa sezione.")

    sezione = _leggi_testo(form, "sezione")
    opzioni = _costruisci_campi_aggiunta_admin()
    if sezione not in opzioni:
        raise ValueError("Sezione carriera non valida.")

    campi_cfg = opzioni[sezione]["campi"]
    dati = {c["nome"]: _leggi_testo(form, c["nome"]) for c in campi_cfg}
    if sezione in ("Incarichi", "Corsi"):
        dati["in_corso"] = form.get("in_corso")

    valido, dati_puliti, errore = _valida_dati_aggiunta_admin(sezione, dati, opzioni)
    if not valido:
        raise ValueError(errore)

    target_raw = _leggi_testo(form, "target_id")
    target_id = None
    if target_raw:
        try:
            target_id = int(target_raw)
        except ValueError:
            raise ValueError("Identificativo voce da modificare non valido.")

    try:
        profile = Profile.query.filter_by(user_id=utente.id).first()
        if profile is None:
            profile = Profile(user_id=utente.id)
            db.session.add(profile)
            db.session.flush()

        if target_id is not None:
            modelli = {
                "Incarichi": ProfileAssignment,
                "Corsi": ProfileCourse,
                "Brevetti e qualifiche": ProfileQualification,
                "Onorificenze": ProfileHonor,
            }
            rec = modelli[sezione].query.filter_by(id=target_id, profile_id=profile.id).first()
            if rec is None:
                raise ValueError("Voce da modificare non trovata sul profilo.")
            for k, v in dati_puliti.items():
                setattr(rec, k, v)
        else:
            rec = _aggiungi_elemento_carriera_da_dati(profile.id, sezione, dati_puliti)
        db.session.commit()

        if sezione == "Incarichi":
            descrizione = descrivi_incarico_utente(rec)
        elif sezione == "Corsi":
            descrizione = descrivi_corso_utente(rec)
        elif sezione == "Brevetti e qualifiche":
            descrizione = descrivi_qualifica_utente(rec)
        else:
            descrizione = descrivi_onorificenza_utente(rec)

        return {"sezione": sezione, "descrizione": descrizione}
    except Exception:
        db.session.rollback()
        raise
