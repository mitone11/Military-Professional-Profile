from flask import Blueprint, current_app, render_template, request, jsonify, url_for
from flask_login import login_required
from sqlalchemy import or_
from sqlalchemy.orm import joinedload

from app.models.models import Course, Profile, ProfileCourse, Rank, Regiment, User


search = Blueprint("search", __name__)

FILTRI_CARRIERA = {
    "regiment_id": {
        "label": "Reggimento",
        "model": Regiment,
        "profile_column": Profile.regiment_id,
        "order_by": Regiment.nome,
        "multiple": True
    },
    "rank_id": {
        "label": "Grado",
        "model": Rank,
        "profile_column": Profile.rank_id,
        "order_by": Rank.ordine,
        "multiple": True
    },
    "course_id": {
        "label": "Corso",
        "model": Course,
        "relation": "profile_courses",
        "target_column": ProfileCourse.course_id,
        "order_by": Course.nome,
        "multiple": True
    }
}

def _costruisci_query_profili(ricerca="", filtri=None):
    """Costruisce la query dei profili applicando i filtri configurati."""

    query = (
        Profile.query
        .join(Profile.user)
        .filter(
            User.role == "user",
            User.account_status == "active",
        )
        .options(
            joinedload(Profile.rank),
            joinedload(Profile.regiment)
        )
    )

    # Ricerca per nome e cognome
    for parola in ricerca.split():
        valore = f"%{parola}%"

        query = query.filter(
            or_(
                Profile.nome.ilike(valore),
                Profile.cognome.ilike(valore)
            )
        )

    # Applicazione automatica dei filtri
    if filtri:
        for parametro, valori in filtri.items():
            configurazione = FILTRI_CARRIERA[parametro]

            if "profile_column" in configurazione:
                query = query.filter(configurazione["profile_column"].in_(valori))
            elif "relation" in configurazione:
                relazione = getattr(Profile, configurazione["relation"])
                query = query.filter(
                    relazione.any(
                        configurazione["target_column"].in_(valori)
                    )
                )

    return query.order_by(
        Profile.cognome.asc(),
        Profile.nome.asc(),
        Profile.id.asc(),
    )

def _leggi_parametri_ricerca():
    """Estrae e valida il testo cercato e i filtri dalla query string."""
    ricerca = request.args.get("nome", "").strip()
    filtri = {}

    for parametro, configurazione in FILTRI_CARRIERA.items():
        valori = request.args.getlist(parametro)

        valori_validi = []

        for valore in valori:
            try:
                valori_validi.append(int(valore))
            except (TypeError, ValueError):
                pass

        if valori_validi:
            filtri[parametro] = valori_validi

    return ricerca, filtri


# ==================================================
# PAGINA PRINCIPALE
# funziona sia in prima apertura che dopo una ricerca senza API
# ==================================================

@search.route("/cerca-carriere")
@login_required
def cerca_profili():
    """Renderizza la pagina di ricerca con la prima pagina di profili e i filtri."""
    # Carica subito la prima pagina; ricerca e filtri usano poi /api/cerca-carriere
    profili = _costruisci_query_profili().paginate(
        page=1,
        per_page=current_app.config["SEARCH_PROFILI_PER_PAGINA"],
        error_out=False
    )

    opzioni_filtri = {}

    for parametro, configurazione in FILTRI_CARRIERA.items():
        modello = configurazione["model"]

        opzioni_filtri[parametro] = (
            modello.query
            .order_by(configurazione["order_by"])
            .all()
        )

    return render_template(
        "search/search_profiles.html",
        profili=profili,
        filtri_configurazione=FILTRI_CARRIERA,
        opzioni_filtri=opzioni_filtri,
        api_search_url=url_for(".api_cerca_profili")
    )


# ==================================================
# API RICERCA PROFILI
# ==================================================

@search.route("/api/cerca-carriere")
@login_required
def api_cerca_profili():
    """Restituisce in JSON i profili filtrati e i metadati di paginazione."""
    ricerca, filtri = _leggi_parametri_ricerca()
    pagina = request.args.get("page", 1, type=int)

    if pagina < 1:
        pagina = 1

    query = _costruisci_query_profili(ricerca, filtri)

    # Paginazione direttamente sul database
    profili = query.paginate(
        page=pagina,
        per_page=current_app.config["SEARCH_PROFILI_PER_PAGINA"],
        error_out=False
    )

    risultati = []

    for profilo in profili.items:

        risultati.append({
            "id": profilo.id,

            "nome": profilo.nome or "",

            "cognome": profilo.cognome or "",

            "foto_url": (
                url_for(
                    "static",
                    filename=profilo.foto
                )
                if profilo.foto else None
            ),

            "grado": (
                profilo.rank.nome
                if profilo.rank
                else "Grado non specificato"
            ),

            "reggimento": (
                profilo.regiment.nome
                if profilo.regiment
                else "Non specificato"
            ),

            "career_url": url_for(
                "main.career.profile_career",
                profile_id=profilo.id,
                origine="ricerca",
            )
        })

    return jsonify({

        "results": risultati,

        "pagination": {
            "page": profili.page,
            "per_page": profili.per_page,
            "total": profili.total,
            "pages": profili.pages,
            "has_next": profili.has_next,
            "has_prev": profili.has_prev,
            "next_num": profili.next_num,
            "prev_num": profili.prev_num
        }

    })
