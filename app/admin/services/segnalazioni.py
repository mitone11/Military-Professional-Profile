# Servizi admin per la revisione delle segnalazioni carriera.

from datetime import datetime, timezone

from sqlalchemy.orm import joinedload

from app.main.career.services import (
    ETICHETTE_STATO,
    TIPI_SEGNALAZIONE,
    descrivi_target_report,
    formatta_data_ora,
)
from app.main.career.servizi_allegati import recupera_allegati_mappa, serializza_allegati
from app.models.models import (
    CareerReport,
    Profile,
    ProfileAssignment,
    ProfileCourse,
    ProfileHonor,
    ProfileQualification,
    db,
)


def _serializza_target_dati(sezione, target_id):
    """Restituisce i campi attuali del record segnalato per precompilare il form admin."""
    if not target_id:
        return None
    if sezione == "Incarichi":
        r = ProfileAssignment.query.filter_by(id=target_id).first()
        if r is None:
            return None
        return {
            "assignment_id": str(r.assignment_id),
            "regiment_id": str(r.regiment_id),
            "data_inizio": r.data_inizio.strftime("%Y-%m") if r.data_inizio else "",
            "data_fine": r.data_fine.strftime("%Y-%m") if r.data_fine else "",
            "in_corso": r.data_fine is None,
        }
    if sezione == "Corsi":
        r = ProfileCourse.query.filter_by(id=target_id).first()
        if r is None:
            return None
        return {
            "course_id": str(r.course_id),
            "data_inizio": r.data_inizio.strftime("%Y-%m") if r.data_inizio else "",
            "data_fine": r.data_fine.strftime("%Y-%m") if r.data_fine else "",
            "in_corso": r.data_fine is None,
        }
    if sezione == "Brevetti e qualifiche":
        r = ProfileQualification.query.filter_by(id=target_id).first()
        if r is None:
            return None
        return {
            "qualification_id": str(r.qualification_id),
            "data_conseguimento": r.data_conseguimento.isoformat() if r.data_conseguimento else "",
            "ente_rilasciante": r.ente_rilasciante or "",
        }
    if sezione == "Onorificenze":
        r = ProfileHonor.query.filter_by(id=target_id).first()
        if r is None:
            return None
        return {
            "honor_id": str(r.honor_id),
            "data_conferimento": r.data_conferimento.isoformat() if r.data_conferimento else "",
            "motivazione": r.motivazione or "",
        }
    return None


def _carica_mappa_profili(profile_ids):
    if not profile_ids:
        return {}
    profili = (
        Profile.query
        .options(
            joinedload(Profile.user),
            joinedload(Profile.rank),
            joinedload(Profile.regiment),
        )
        .filter(Profile.id.in_(profile_ids))
        .all()
    )
    return {p.id: p for p in profili}


def _info_richiedente(profile_id, profili_mappa):
    profile = profili_mappa.get(profile_id)
    if profile is None:
        return {
            "profile_id": profile_id,
            "user_id": None,
            "nome_completo": f"Profilo #{profile_id}",
            "grado": "Non specificato",
            "reggimento": "Non specificato",
            "email": "Non disponibile",
        }
    nome_completo = " ".join(x for x in (profile.nome, profile.cognome) if x).strip() or f"Profilo #{profile.id}"
    return {
        "profile_id": profile.id,
        "user_id": profile.user_id,
        "nome_completo": nome_completo,
        "grado": profile.rank.nome if profile.rank else "Non specificato",
        "reggimento": profile.regiment.nome if profile.regiment else "Non specificato",
        "email": profile.user.email if profile.user else "Non disponibile",
    }


def recupera_segnalazioni_admin(stato_filtro="in_attesa"):
    """Recupera tutte le segnalazioni utente con allegati, KPI e ordinamento cronologico."""
    tutte = CareerReport.query.order_by(CareerReport.created_at.desc(), CareerReport.id.desc()).all()

    profili_mappa = _carica_mappa_profili({r.profile_id for r in tutte})
    allegati_mappa = recupera_allegati_mappa([r.id for r in tutte])

    voci = []
    for r in tutte:
        voci.append({
            "id": r.id,
            "sezione": r.sezione,
            "tipo": r.tipo,
            "tipo_label": TIPI_SEGNALAZIONE.get(r.tipo, r.tipo),
            "target_id": r.target_id,
            "target_dati": _serializza_target_dati(r.sezione, r.target_id) if r.tipo == "correzione" and r.target_id else None,
            "dato_interessato": descrivi_target_report(r.sezione, r.target_id),
            "descrizione": r.descrizione,
            "allegati": serializza_allegati(allegati_mappa.get(r.id, [])),
            "status": r.status,
            "status_label": ETICHETTE_STATO.get(r.status, r.status),
            "richiedente": _info_richiedente(r.profile_id, profili_mappa),
            "inviata_il": formatta_data_ora(r.created_at),
            "reviewed_at_str": formatta_data_ora(r.reviewed_at) if r.reviewed_at else None,
            "admin_notes": r.admin_notes,
            "_sort_created": r.created_at.replace(tzinfo=None) if r.created_at else datetime.min,
        })

    in_attesa = sorted([v for v in voci if v["status"] == "in_attesa"], key=lambda x: x["_sort_created"])
    confermate = sorted([v for v in voci if v["status"] == "confermato"], key=lambda x: x["_sort_created"], reverse=True)
    rifiutate = sorted([v for v in voci if v["status"] == "rifiutato"], key=lambda x: x["_sort_created"], reverse=True)

    if stato_filtro == "confermato":
        visibili = confermate
    elif stato_filtro == "rifiutato":
        visibili = rifiutate
    elif stato_filtro == "all":
        visibili = in_attesa + confermate + rifiutate
    else:
        stato_filtro = "in_attesa"
        visibili = in_attesa

    return {
        "stato_filtro": stato_filtro,
        "kpi": {
            "in_attesa": len(in_attesa),
            "confermate": len(confermate),
            "rifiutate": len(rifiutate),
        },
        "segnalazioni": visibili,
    }


def valuta_segnalazione_admin(report_id, decisione, admin_notes, admin_user_id):
    """Segna una segnalazione come confermata o rifiutata con eventuali note admin."""
    if decisione not in {"approve", "reject"}:
        raise ValueError("Decisione non valida.")

    note = (admin_notes or "").strip() or None
    if decisione == "reject" and not note:
        raise ValueError("Inserisci una motivazione per il rifiuto della segnalazione.")

    ora = datetime.now(timezone.utc).replace(tzinfo=None)
    try:
        report = CareerReport.query.filter_by(id=report_id).with_for_update().first()
        if report is None:
            raise ValueError("Segnalazione non trovata.")
        if report.status != "in_attesa":
            raise ValueError("Questa segnalazione è già stata valutata.")

        report.status = "confermato" if decisione == "approve" else "rifiutato"
        report.reviewed_at = ora
        report.reviewed_by = admin_user_id
        report.admin_notes = note
        db.session.commit()
        return report
    except Exception:
        db.session.rollback()
        raise
