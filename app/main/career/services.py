# Lettura della carriera e gestione delle segnalazioni utente.

from flask import current_app
from sqlalchemy.orm import joinedload

from app.models.models import (
    Assignment,
    CareerReport,
    Course,
    Honor,
    ProfileAssignment,
    ProfileCourse,
    ProfileHonor,
    ProfileQualification,
    Qualification,
    Regiment,
    db,
)
from .servizi_allegati import (
    recupera_allegati_mappa,
    salva_allegati_report,
    serializza_allegati,
)

TIPI_SEGNALAZIONE = {
    "correzione": "Dato da correggere",
    "aggiunta": "Dato mancante",
}

ETICHETTE_STATO = {
    "in_attesa": "In attesa",
    "confermato": "Confermata",
    "rifiutato": "Rifiutata",
}


def formatta_data(data, valore_assente="Non indicata"):
    return valore_assente if data is None else data.strftime("%d/%m/%Y")


def formatta_data_ora(dt):
    return "Non disponibile" if dt is None else dt.strftime("%d/%m/%Y %H:%M")


def descrivi_incarico_utente(incarico):
    nome_incarico = incarico.assignment.nome if incarico.assignment else "Incarico"
    nome_reggimento = incarico.regiment.nome if incarico.regiment else "Reggimento"
    return f"{nome_incarico} · {nome_reggimento} · dal {formatta_data(incarico.data_inizio)} al {formatta_data(incarico.data_fine, 'In corso')}"


def descrivi_corso_utente(corso):
    nome = corso.course.nome if corso.course else "Corso"
    return f"{nome} · Dal {formatta_data(corso.data_inizio)} al {formatta_data(corso.data_fine, 'In corso')}"


def descrivi_qualifica_utente(qualifica):
    nome = qualifica.qualification.nome if qualifica.qualification else "Qualifica"
    tipologia = qualifica.qualification.tipologia if qualifica.qualification and qualifica.qualification.tipologia else None
    descrizione = f"{nome} · {tipologia} · Conseguita il {formatta_data(qualifica.data_conseguimento)}" if tipologia else f"{nome} · Conseguita il {formatta_data(qualifica.data_conseguimento)}"
    if qualifica.ente_rilasciante:
        descrizione += f" · Ente: {qualifica.ente_rilasciante}"
    return descrizione


def descrivi_onorificenza_utente(onorificenza):
    nome = onorificenza.honor.nome if onorificenza.honor else "Onorificenza"
    descrizione = f"{nome} · Conferita il {formatta_data(onorificenza.data_conferimento)}"
    if onorificenza.honor and onorificenza.honor.ente:
        descrizione += f" · Ente: {onorificenza.honor.ente}"
    if onorificenza.motivazione:
        descrizione += f" · Motivazione: {onorificenza.motivazione}"
    return descrizione


def recupera_sezioni_carriera(profile):
    """Carica le quattro sezioni della carriera del profilo ordinate cronologicamente."""
    incarichi = (
        ProfileAssignment.query
        .options(joinedload(ProfileAssignment.assignment), joinedload(ProfileAssignment.regiment))
        .filter_by(profile_id=profile.id)
        .order_by(ProfileAssignment.data_inizio.desc(), ProfileAssignment.id.desc())
        .all()
    )
    corsi = (
        ProfileCourse.query
        .options(joinedload(ProfileCourse.course))
        .filter_by(profile_id=profile.id)
        .order_by(ProfileCourse.data_inizio.desc(), ProfileCourse.id.desc())
        .all()
    )
    qualifiche = (
        ProfileQualification.query
        .options(joinedload(ProfileQualification.qualification))
        .filter_by(profile_id=profile.id)
        .order_by(ProfileQualification.data_conseguimento.desc(), ProfileQualification.id.desc())
        .all()
    )
    onorificenze = (
        ProfileHonor.query
        .options(joinedload(ProfileHonor.honor))
        .filter_by(profile_id=profile.id)
        .order_by(ProfileHonor.data_conferimento.desc(), ProfileHonor.id.desc())
        .all()
    )

    return {
        "Incarichi": [
            {"id": i.id, "etichetta": descrivi_incarico_utente(i)}
            for i in incarichi
        ],
        "Corsi": [
            {"id": c.id, "etichetta": descrivi_corso_utente(c)}
            for c in corsi
        ],
        "Brevetti e qualifiche": [
            {"id": q.id, "etichetta": descrivi_qualifica_utente(q)}
            for q in qualifiche
        ],
        "Onorificenze": [
            {"id": o.id, "etichetta": descrivi_onorificenza_utente(o)}
            for o in onorificenze
        ],
    }


def recupera_opzioni_aggiunta():
    """Restituisce i cataloghi carriera per l'inserimento elementi dal pannello admin."""
    return {
        "incarichi": [{"id": r.id, "nome": r.nome} for r in Assignment.query.order_by(Assignment.nome.asc()).all()],
        "reggimenti": [{"id": r.id, "nome": r.nome} for r in Regiment.query.order_by(Regiment.nome.asc()).all()],
        "corsi": [{"id": r.id, "nome": r.nome} for r in Course.query.order_by(Course.nome.asc()).all()],
        "qualifiche": [
            {"id": r.id, "nome": f"{r.nome} ({r.tipologia})" if r.tipologia else r.nome}
            for r in Qualification.query.order_by(Qualification.nome.asc()).all()
        ],
        "onorificenze": [
            {"id": r.id, "nome": f"{r.nome} · {r.ente}" if r.ente else r.nome}
            for r in Honor.query.order_by(Honor.nome.asc()).all()
        ],
    }


_TARGET_PER_SEZIONE = {
    "Incarichi": (ProfileAssignment, descrivi_incarico_utente),
    "Corsi": (ProfileCourse, descrivi_corso_utente),
    "Brevetti e qualifiche": (ProfileQualification, descrivi_qualifica_utente),
    "Onorificenze": (ProfileHonor, descrivi_onorificenza_utente),
}


def descrivi_target_report(sezione, target_id):
    """Recupera dal DB la descrizione aggiornata del record segnalato, se presente."""
    if not target_id or sezione not in _TARGET_PER_SEZIONE:
        return None
    modello, descrivi_fn = _TARGET_PER_SEZIONE[sezione]
    record = modello.query.filter_by(id=target_id).first()
    return descrivi_fn(record) if record is not None else "Voce non più presente"


def salva_segnalazione(form, files, profile):
    """Valida e salva una segnalazione (errore o dato mancante) con eventuali allegati."""
    sezione = (form.get("sezione") or "").strip()
    tipo = (form.get("tipo") or "").strip()
    target_raw = (form.get("dato_interessato") or "").strip()
    descrizione = (form.get("descrizione") or "").strip()

    max_len = current_app.config["CAREER_REPORT_MAX_LEN"]
    if sezione not in current_app.config["CAREER_SEZIONI_VALIDE"]:
        raise ValueError("Seleziona una sezione valida della carriera.")
    if tipo not in TIPI_SEGNALAZIONE:
        raise ValueError("Seleziona il tipo di segnalazione.")
    if not descrizione:
        raise ValueError("Inserisci una descrizione.")
    if len(descrizione) > max_len:
        raise ValueError(f"La descrizione non può superare {max_len} caratteri.")

    target_id = None
    if tipo == "correzione":
        if not target_raw:
            raise ValueError("Seleziona il dato da correggere.")
        try:
            target_id = int(target_raw)
        except ValueError:
            raise ValueError("Voce selezionata non valida.")
        modello, _ = _TARGET_PER_SEZIONE[sezione]
        if modello.query.filter_by(id=target_id, profile_id=profile.id).first() is None:
            raise ValueError("La voce selezionata non appartiene al tuo profilo.")

    report = CareerReport(
        profile_id=profile.id,
        sezione=sezione,
        tipo=tipo,
        target_id=target_id,
        descrizione=descrizione,
        status="in_attesa",
    )
    db.session.add(report)
    db.session.flush()

    salva_allegati_report(files, profile.user_id, sezione, report.id)
    db.session.commit()
    return report


def recupera_segnalazioni_utente(profile):
    """Restituisce le segnalazioni dell'utente raggruppate per stato."""
    reports = (
        CareerReport.query
        .filter_by(profile_id=profile.id)
        .order_by(CareerReport.created_at.desc(), CareerReport.id.desc())
        .all()
    )
    allegati_mappa = recupera_allegati_mappa([r.id for r in reports])

    in_attesa, confermate, rifiutate = [], [], []
    for r in reports:
        item = {
            "id": r.id,
            "sezione": r.sezione,
            "tipo": r.tipo,
            "tipo_label": TIPI_SEGNALAZIONE.get(r.tipo, r.tipo),
            "dato_interessato": descrivi_target_report(r.sezione, r.target_id),
            "descrizione": r.descrizione,
            "status": r.status,
            "status_label": ETICHETTE_STATO.get(r.status, r.status),
            "created_at_str": formatta_data_ora(r.created_at),
            "reviewed_at_str": formatta_data_ora(r.reviewed_at) if r.reviewed_at else None,
            "admin_notes": r.admin_notes,
            "allegati": serializza_allegati(allegati_mappa.get(r.id, [])),
        }
        if r.status == "in_attesa":
            in_attesa.append(item)
        elif r.status == "confermato":
            confermate.append(item)
        else:
            rifiutate.append(item)

    return in_attesa, confermate, rifiutate
