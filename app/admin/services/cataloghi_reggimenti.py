# Servizi admin per cataloghi e reggimenti.

from pathlib import Path
from uuid import uuid4

from sqlalchemy.exc import IntegrityError

from app.models.models import (
    Assignment,
    Course,
    Honor,
    Qualification,
    Rank,
    Regiment,
    db,
)

CATALOGHI_CONFIG = {
    "incarichi": {
        "titolo": "Incarichi",
        "singolare": "incarico",
        "emoji": "💼",
        "descrizione": "Catalogo degli incarichi assegnabili al personale.",
        "modello": Assignment,
        "ordine": Assignment.nome.asc(),
        "campi": [
            {"nome": "nome", "etichetta": "Denominazione incarico", "tipo": "text", "obbligatorio": True, "maxlength": 120},
        ],
        "colonne": [("nome", "Denominazione")],
    },
    "corsi": {
        "titolo": "Corsi",
        "singolare": "corso",
        "emoji": "🎓",
        "descrizione": "Catalogo dei corsi di formazione e specializzazione.",
        "modello": Course,
        "ordine": Course.nome.asc(),
        "campi": [
            {"nome": "nome", "etichetta": "Denominazione corso", "tipo": "text", "obbligatorio": True, "maxlength": 120},
            {"nome": "ente", "etichetta": "Ente erogatore", "tipo": "text", "obbligatorio": False, "maxlength": 120},
            {"nome": "descrizione", "etichetta": "Descrizione", "tipo": "textarea", "obbligatorio": False},
        ],
        "colonne": [("nome", "Denominazione"), ("ente", "Ente")],
    },
    "qualifiche": {
        "titolo": "Brevetti e qualifiche",
        "singolare": "brevetto o qualifica",
        "emoji": "🪂",
        "descrizione": "Catalogo dei brevetti, abilitazioni e qualifiche militari.",
        "modello": Qualification,
        "ordine": Qualification.nome.asc(),
        "cartella_immagine": "distintivi",
        "campi": [
            {"nome": "nome", "etichetta": "Denominazione", "tipo": "text", "obbligatorio": True, "maxlength": 120},
            {"nome": "tipologia", "etichetta": "Tipologia (es. Brevetto, Qualifica, Abilitazione)", "tipo": "text", "obbligatorio": True, "maxlength": 80},
            {"nome": "descrizione", "etichetta": "Descrizione", "tipo": "textarea", "obbligatorio": False},
        ],
        "colonne": [("nome", "Denominazione"), ("tipologia", "Tipologia")],
    },
    "onorificenze": {
        "titolo": "Onorificenze",
        "singolare": "onorificenza",
        "emoji": "🏅",
        "descrizione": "Catalogo delle decorazioni, medaglie e onorificenze.",
        "modello": Honor,
        "ordine": Honor.nome.asc(),
        "cartella_immagine": "distintivi",
        "campi": [
            {"nome": "nome", "etichetta": "Denominazione onorificenza", "tipo": "text", "obbligatorio": True, "maxlength": 120},
            {"nome": "categoria", "etichetta": "Categoria (es. Merito, Anzianità, Operazioni)", "tipo": "text", "obbligatorio": False, "maxlength": 80},
            {"nome": "ente", "etichetta": "Ente conferente", "tipo": "text", "obbligatorio": False, "maxlength": 120},
            {"nome": "descrizione", "etichetta": "Descrizione", "tipo": "textarea", "obbligatorio": False},
        ],
        "colonne": [("nome", "Denominazione"), ("categoria", "Categoria"), ("ente", "Ente")],
    },
    "gradi": {
        "titolo": "Gradi",
        "singolare": "grado",
        "emoji": "⭐",
        "descrizione": "Catalogo gerarchico dei gradi militari.",
        "modello": Rank,
        "ordine": Rank.ordine.asc(),
        "cartella_immagine": "gradi",
        "campi": [
            {"nome": "nome", "etichetta": "Denominazione grado", "tipo": "text", "obbligatorio": True, "maxlength": 80},
            {"nome": "categoria", "etichetta": "Categoria (es. Ufficiali, Sottufficiali, Graduati)", "tipo": "text", "obbligatorio": True, "maxlength": 80},
            {"nome": "ordine", "etichetta": "Ordine gerarchico (numero)", "tipo": "int", "obbligatorio": True},
            {"nome": "descrizione", "etichetta": "Descrizione", "tipo": "textarea", "obbligatorio": False},
        ],
        "colonne": [("nome", "Grado"), ("categoria", "Categoria"), ("ordine", "Ordine")],
    },
}


def ottieni_riepilogo_cataloghi():
    return [
        {
            "categoria": categoria,
            "titolo": cfg["titolo"],
            "emoji": cfg["emoji"],
            "descrizione": cfg["descrizione"],
            "totale": cfg["modello"].query.count(),
        }
        for categoria, cfg in CATALOGHI_CONFIG.items()
    ]


def ottieni_config_catalogo(categoria):
    return CATALOGHI_CONFIG.get(categoria)


def ottieni_elementi_catalogo(categoria):
    cfg = ottieni_config_catalogo(categoria)
    if cfg is None:
        return None
    return cfg["modello"].query.order_by(cfg["ordine"]).all()


def _salva_immagine_static(files, campo_file, sottocartella, static_folder):
    """Valida e salva un'immagine in static/images/<sottocartella>/ restituendo il path relativo."""
    file = files.get(campo_file) if files else None
    if not file or not file.filename or not static_folder:
        return None

    estensione = Path(file.filename).suffix.lower()
    if estensione not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise ValueError("Formato immagine non consentito (usa PNG, JPG, JPEG o WEBP).")

    file.stream.seek(0, 2)
    dimensione = file.stream.tell()
    file.stream.seek(0)
    if dimensione > 5 * 1024 * 1024:
        raise ValueError("L'immagine non può superare 5 MB.")

    cartella = Path(static_folder) / "images" / sottocartella
    cartella.mkdir(parents=True, exist_ok=True)
    nome_file = f"{uuid4().hex}{estensione}"
    file.save(cartella / nome_file)
    return f"images/{sottocartella}/{nome_file}"


def salva_elemento_catalogo(categoria, form, item_id=None, files=None, static_folder=None):
    cfg = ottieni_config_catalogo(categoria)
    if cfg is None:
        raise ValueError("Catalogo non valido.")

    modello = cfg["modello"]
    valori = {}

    for campo in cfg["campi"]:
        nome = campo["nome"]
        raw = (form.get(nome) or "").strip()
        if campo["obbligatorio"] and not raw:
            raise ValueError(f"Il campo '{campo['etichetta']}' è obbligatorio.")
        if not raw:
            valori[nome] = None
            continue
        if campo["tipo"] == "int":
            try:
                valori[nome] = int(raw)
            except ValueError:
                raise ValueError(f"Il campo '{campo['etichetta']}' deve essere un numero intero.")
        else:
            valori[nome] = raw

    try:
        if item_id is not None:
            elemento = modello.query.filter_by(id=item_id).first()
            if elemento is None:
                raise ValueError("Elemento non trovato.")
        else:
            elemento = modello()
            db.session.add(elemento)

        for k, v in valori.items():
            setattr(elemento, k, v)

        cartella_img = cfg.get("cartella_immagine")
        if cartella_img:
            nuova_img = _salva_immagine_static(files, "immagine_file", cartella_img, static_folder)
            if nuova_img:
                elemento.immagine = nuova_img
            elif form.get("rimuovi_immagine") == "on":
                elemento.immagine = None

        db.session.commit()
        return elemento
    except Exception:
        db.session.rollback()
        raise


def elimina_elemento_catalogo(categoria, item_id):
    cfg = ottieni_config_catalogo(categoria)
    if cfg is None:
        raise ValueError("Catalogo non valido.")

    elemento = cfg["modello"].query.filter_by(id=item_id).first()
    if elemento is None:
        raise ValueError("Elemento non trovato.")

    try:
        db.session.delete(elemento)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ValueError(
            "Impossibile eliminare questo elemento perché è già utilizzato "
            "nella carriera di uno o più militari o in una proposta."
        )
    except Exception:
        db.session.rollback()
        raise


def ottieni_tutti_reggimenti():
    return Regiment.query.order_by(Regiment.nome.asc()).all()


def parse_coordinate(lat_raw, lon_raw):
    """Valida e converte latitudine e longitudine (entrambe vuote o entrambe valide)."""
    if bool(lat_raw) != bool(lon_raw):
        raise ValueError("Inserisci coordinate valide, entrambe presenti oppure entrambe vuote.")
    if not lat_raw:
        return None, None
    try:
        lat = float(lat_raw)
        lon = float(lon_raw)
    except ValueError:
        raise ValueError("Le coordinate inserite non sono valide.")
    if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
        raise ValueError("Le coordinate inserite non sono valide.")
    return lat, lon


def crea_reggimento(form, files=None, static_folder=None):
    """Valida i campi e crea un nuovo reggimento."""
    nome = (form.get("nome") or "").strip()
    if not nome:
        raise ValueError("Il nome del reggimento è obbligatorio.")

    lat, lon = parse_coordinate(
        (form.get("latitudine") or "").strip(),
        (form.get("longitudine") or "").strip(),
    )
    simbolo = _salva_immagine_static(files, "simbolo_file", "reggimenti", static_folder) or (form.get("simbolo") or "").strip() or None

    reggimento = Regiment(
        nome=nome,
        sede=(form.get("sede") or "").strip() or None,
        descrizione=(form.get("descrizione") or "").strip() or None,
        storia=(form.get("storia") or "").strip() or None,
        simbolo=simbolo,
        latitudine=lat,
        longitudine=lon,
    )
    db.session.add(reggimento)
    db.session.commit()
    return reggimento


def aggiorna_reggimento(reggimento, form, files, static_folder):
    """Valida e aggiorna un reggimento esistente, gestendo l'upload del simbolo."""
    nome = (form.get("nome") or "").strip()
    if not nome:
        raise ValueError("La denominazione è obbligatoria.")

    lat, lon = parse_coordinate(
        (form.get("latitudine") or "").strip(),
        (form.get("longitudine") or "").strip(),
    )
    nuovo_simbolo = _salva_immagine_static(files, "simbolo_file", "reggimenti", static_folder)

    reggimento.nome = nome
    reggimento.sede = (form.get("sede") or "").strip() or None
    reggimento.descrizione = (form.get("descrizione") or "").strip() or None
    reggimento.storia = (form.get("storia") or "").strip() or None
    reggimento.latitudine = lat
    reggimento.longitudine = lon

    if nuovo_simbolo:
        reggimento.simbolo = nuovo_simbolo
    elif form.get("rimuovi_simbolo") == "on":
        reggimento.simbolo = None

    try:
        db.session.commit()
        return reggimento
    except Exception:
        db.session.rollback()
        raise


def elimina_reggimento(regiment_id):
    """Elimina un reggimento se non è referenziato da profili o incarichi."""
    reggimento = Regiment.query.filter_by(id=regiment_id).first()
    if reggimento is None:
        raise ValueError("Reggimento non trovato.")

    try:
        db.session.delete(reggimento)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ValueError(
            "Impossibile eliminare questo reggimento perché è già utilizzato "
            "nel profilo o nella carriera di uno o più militari."
        )
    except Exception:
        db.session.rollback()
        raise
