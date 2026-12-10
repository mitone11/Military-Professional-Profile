# Gestione degli allegati per le segnalazioni sulla carriera.

import mimetypes
from pathlib import Path
from uuid import uuid4

from flask import abort, current_app
from werkzeug.utils import secure_filename

from app.models.models import CareerProposalAttachment, CareerReport, Profile, db

_FIRME_AMMESSE = {
    "pdf": b"%PDF-",
    "jpg": b"\xff\xd8\xff",
    "jpeg": b"\xff\xd8\xff",
    "png": b"\x89PNG\r\n\x1a\n",
}


def verifica_contenuto_file(file, estensione):
    """Verifica i magic bytes del file rispetto all'estensione dichiarata."""
    firma_attesa = _FIRME_AMMESSE.get(estensione)
    if firma_attesa is None:
        return False
    file.stream.seek(0)
    firma_letta = file.stream.read(len(firma_attesa))
    file.stream.seek(0)
    return firma_letta == firma_attesa


def valida_allegato(file):
    """Valida presenza, estensione, magic bytes e dimensione di un file allegato."""
    if not file or not file.filename:
        return False, "File non valido."

    nome_file = secure_filename(file.filename)
    if not nome_file or "." not in nome_file:
        return False, "Nome del file non valido."

    estensione = nome_file.rsplit(".", 1)[1].lower()
    if estensione not in current_app.config["CAREER_ALLOWED_EXTENSIONS"]:
        return False, "Formato non consentito. Usa PDF, JPG, JPEG o PNG."

    if not verifica_contenuto_file(file, estensione):
        return False, "Il contenuto del file non corrisponde al formato dichiarato."

    file.stream.seek(0, 2)
    dimensione = file.stream.tell()
    file.stream.seek(0)

    if dimensione <= 0:
        return False, "Il file è vuoto."

    dimensione_massima = current_app.config["CAREER_MAX_FILE_SIZE"]
    if dimensione > dimensione_massima:
        limite_mb = dimensione_massima // (1024 * 1024)
        return False, f"Il file supera il limite massimo di {limite_mb} MB."

    return True, None


def elimina_file_fisici(percorsi):
    """Elimina dal disco eventuali file fisici rimasti orfani."""
    for percorso in percorsi:
        try:
            path = Path(percorso)
            if path.is_file():
                path.unlink()
        except OSError:
            current_app.logger.exception("Impossibile eliminare un file allegato.")


def salva_allegati_report(files, user_id, sezione, report_id):
    """Valida e salva su disco e nel DB gli allegati di una segnalazione."""
    sezioni_valide = current_app.config["CAREER_SEZIONI_VALIDE"]
    max_allegati = current_app.config["CAREER_MAX_ALLEGATI"]
    if sezione not in sezioni_valide:
        raise ValueError("Sezione non valida.")
    if not isinstance(user_id, int) or user_id <= 0:
        raise ValueError("Identificativo utente non valido.")

    files_validi = [f for f in (files or []) if f and f.filename]
    if not files_validi:
        return []
    if len(files_validi) > max_allegati:
        raise ValueError(f"Puoi allegare al massimo {max_allegati} file per segnalazione.")

    cartella = (
        Path(current_app.config["CAREER_UPLOAD_FOLDER"])
        / f"user_{user_id}"
        / sezione.lower().replace(" ", "_")
    )
    cartella.mkdir(parents=True, exist_ok=True)

    percorsi_salvati = []
    try:
        allegati = []
        for file in files_validi:
            valido, errore = valida_allegato(file)
            if not valido:
                raise ValueError(errore)

            nome_sicuro = secure_filename(file.filename)
            estensione = nome_sicuro.rsplit(".", 1)[1].lower()
            nome_univoco = f"{uuid4().hex}.{estensione}"
            percorso = cartella / nome_univoco
            file.save(percorso)
            percorsi_salvati.append(percorso)

            allegato = CareerProposalAttachment(
                proposal_type="report",
                proposal_id=report_id,
                nome_originale=nome_sicuro,
                nome_file=percorso.name,
                percorso=str(percorso),
                dimensione=percorso.stat().st_size,
                estensione=estensione,
            )
            db.session.add(allegato)
            allegati.append(allegato)
        return allegati
    except Exception:
        elimina_file_fisici(percorsi_salvati)
        raise


def recupera_allegati_mappa(report_ids):
    """Restituisce {report_id: [CareerProposalAttachment, ...]} per le segnalazioni indicate."""
    ids = list(set(report_ids or []))
    if not ids:
        return {}
    righe = (
        CareerProposalAttachment.query
        .filter(
            CareerProposalAttachment.proposal_type == "report",
            CareerProposalAttachment.proposal_id.in_(ids),
        )
        .order_by(CareerProposalAttachment.uploaded_at.asc(), CareerProposalAttachment.id.asc())
        .all()
    )
    mappa = {}
    for riga in righe:
        mappa.setdefault(riga.proposal_id, []).append(riga)
    return mappa


def serializza_allegati(allegati):
    """Converte una lista di allegati in dizionari sicuri per i template."""
    return [
        {
            "id": a.id,
            "nome_originale": a.nome_originale,
            "estensione": a.estensione,
            "dimensione": a.dimensione,
        }
        for a in (allegati or [])
    ]


def autorizza_e_risolvi_allegato(attachment_id, user):
    """Verifica esistenza, permessi (proprietario o admin) e percorso fisico del file."""
    allegato = CareerProposalAttachment.query.filter_by(id=attachment_id).first()
    if allegato is None or allegato.proposal_type != "report":
        abort(404)

    report = CareerReport.query.filter_by(id=allegato.proposal_id).first()
    if report is None:
        abort(404)

    profilo = Profile.query.filter_by(user_id=user.id).first()
    e_admin = user.role == "admin"
    e_proprietario = profilo is not None and report.profile_id == profilo.id
    if not (e_admin or e_proprietario):
        abort(403)

    cartella_upload = Path(current_app.config["CAREER_UPLOAD_FOLDER"]).resolve()
    percorso_file = Path(allegato.percorso).resolve()
    try:
        percorso_file.relative_to(cartella_upload)
    except ValueError:
        abort(403)

    if not percorso_file.is_file():
        abort(404)

    mimetype = mimetypes.guess_type(allegato.nome_originale)[0] or "application/octet-stream"
    return allegato, percorso_file, mimetype
