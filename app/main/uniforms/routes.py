from app.models.models import db, Rank, Qualification, Honor, User, Profile
from flask import Blueprint, current_app, jsonify, render_template, request, url_for
from flask_login import current_user, login_required
from pathlib import Path
import re

uniforms = Blueprint("uniforms", __name__)

# uniforme.svg contiene ~390 layer <image>, quasi tutti nascosti con display:none all'avvio.
# Se lasciassimo xlink:href su tutti, il browser scaricherebbe centinaia di immagini inutilmente
# all'apertura della pagina. Spostando l'URL in data-href sui soli tag nascosti, il browser
# scarica subito solo i layer visibili; gli altri vengono caricati da uniform_configurator.js solo al click.
_RE_TAG_IMMAGINE = re.compile(r'<image\b[^>]*/>', re.DOTALL)        # Trova ogni tag <image ... />
_RE_NASCOSTO = re.compile(r'display\s*:\s*none', re.IGNORECASE)      # Riconosce display:none nello stile
_RE_HREF = re.compile(r'\s(?:xlink:)?href="([^"]+)"')                # Trova xlink:href="..." oppure href="..."


def _nascondi_caricamento_immagine(match: re.Match) -> str:
    """Rimanda il download di un <image> nascosto spostando href/xlink:href in data-href.

    Esempio:
      Input:  '<image id="genio" xlink:href="/static/.../genio.webp" style="display:none" />'
      Output: '<image id="genio" style="display:none" data-href="/static/.../genio.webp" />'
    """
    tag = match.group(0)                                             # group(0) = l'intero tag <image ... /> trovato
    if not _RE_NASCOSTO.search(tag):                                 # Se il layer è visibile all'avvio,
        return tag                                                   # lo lasciamo intatto così si carica subito.

    href_trovato = _RE_HREF.search(tag)                              # Cerca l'attributo href / xlink:href.
    if not href_trovato:
        return tag

    url_immagine = href_trovato.group(1)                             # group(1) = solo il testo tra (...) cioè l'URL
    tag_senza_href = _RE_HREF.sub("", tag)                           # Rimuove href / xlink:href dal tag.
    return tag_senza_href[:-2] + f' data-href="{url_immagine}" />'   # Inserisce data-href="..." per il lazy-load JS.


def _prepara_svg_uniforme(percorso_svg: Path, prefisso_uniforms: str) -> str:
    """Prepara uniforme.svg per il browser: aggiorna i path statici e attiva il lazy-load.

    Esempio:
      Input:  percorso_svg=Path(".../uniforme.svg"), prefisso_uniforms="/static/images/uniforms/"
      Output: stringa XML con path "/static/images/uniforms/..." e data-href sui layer nascosti.
    """
    raw_svg = percorso_svg.read_text(encoding="utf-8")
    # I path nell'SVG sono relativi alla cartella uniforms/: aggiungiamo il prefisso /static/...
    raw_svg = (
        raw_svg
        .replace('xlink:href="distintivi_catalogo/', f'xlink:href="{prefisso_uniforms}distintivi_catalogo/')
        .replace('href="distintivi_catalogo/', f'href="{prefisso_uniforms}distintivi_catalogo/')
        .replace('xlink:href="elementi_base/', f'xlink:href="{prefisso_uniforms}elementi_base/')
        .replace('href="elementi_base/', f'href="{prefisso_uniforms}elementi_base/')
    )
    # .sub(funzione, testo) scorre raw_svg, passa ogni <image ... /> trovato alla funzione
    # _nascondi_caricamento_immagine e sostituisce il tag con il valore restituito.
    return _RE_TAG_IMMAGINE.sub(_nascondi_caricamento_immagine, raw_svg)

@uniforms.route("/uniformi")
@login_required
def uniformi():
    """Mostra la pagina principale della sezione Uniformi con le due sotto-sezioni."""
    sezioni = [
        {
            "titolo": "Scopri distintivi, gradi e mostreggiature",
            "emoji": "🔎",
            "descrizione": "Esplora distintivi, gradi, qualifiche/brevetti e onorificenze dell'Esercito Italiano.",
            "url": url_for(".uniformi_approfondisci"),
        },
        {
            "titolo": "Crea la tua uniforme",
            "emoji": "🪖",
            "descrizione": "Crea la tua uniforme personalizzata e condividila con gli altri utenti.",
            "url": url_for(".crea_la_tua_uniforme"),
        },
    ]
    utenti_attivi = User.query.filter_by(
        role="user",
        account_status="active"
    ).count()

    return render_template(
        "uniforms/uniforms_home.html",
        utenti_attivi=utenti_attivi,
        sezioni=sezioni
    )

@uniforms.route("/crea-la-tua-uniforme")
@login_required
def crea_la_tua_uniforme():
    """Mostra il configuratore interattivo SVG dell'uniforme."""
    percorso_svg = (
            Path(current_app.root_path)
            / "static"
            / "images"
            / "uniforms"
            / "uniforme.svg"
    )

    try:
        prefisso_uniforms = url_for(
            "static",
            filename="images/uniforms/"
        )
        uniforme_svg = _prepara_svg_uniforme(percorso_svg, prefisso_uniforms)
    except OSError:
        uniforme_svg = None

    return render_template(
        "uniforms/uniform_configurator.html",
        uniforme_svg=uniforme_svg
    )


def salva_foto_profilo(file, profile_id, static_folder, solo_jpg=False):
    """Valida e salva una foto profilo dentro static/images/profiles/ restituendo il path relativo."""
    if not file or not file.filename:
        raise ValueError("Immagine non valida.")

    cartella_profili = Path(static_folder) / "images" / "profiles"
    cartella_profili.mkdir(parents=True, exist_ok=True)

    if solo_jpg:
        raw_bytes = file.read()
        if not raw_bytes or len(raw_bytes) > 10 * 1024 * 1024:
            raise ValueError("Immagine non valida o troppo grande.")
        if not raw_bytes.startswith(b"\xff\xd8\xff"):
            raise ValueError("Formato immagine non supportato (atteso JPG).")
        nome_file = f"uniforme_profile_{profile_id}.jpg"
        (cartella_profili / nome_file).write_bytes(raw_bytes)
        return f"images/profiles/{nome_file}"

    estensione = Path(file.filename).suffix.lower()
    if estensione not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise ValueError("Formato foto non consentito (usa PNG, JPG, JPEG o WEBP).")

    file.stream.seek(0, 2)
    dimensione = file.stream.tell()
    file.stream.seek(0)
    if dimensione <= 0 or dimensione > 5 * 1024 * 1024:
        raise ValueError("La foto non può superare 5 MB.")

    nome_file = f"profile_{profile_id}{estensione}"
    (cartella_profili / nome_file).write_bytes(file.read())
    return f"images/profiles/{nome_file}"


@uniforms.route("/salva-foto-profilo-uniforme", methods=["POST"])
@login_required
def salva_foto_profilo_uniforme():
    """Salva l'immagine dell'uniforme esportata come foto del profilo utente."""
    profile = Profile.query.filter_by(user_id=current_user.id).first()
    if profile is None:
        return jsonify({
            "ok": False,
            "error": "Profilo personale non trovato."
        }), 404

    try:
        rel_path = salva_foto_profilo(
            request.files.get("foto"),
            profile.id,
            current_app.static_folder,
            solo_jpg=True,
        )
    except ValueError as errore:
        return jsonify({"ok": False, "error": str(errore)}), 400

    profile.foto = rel_path
    db.session.commit()

    return jsonify({
        "ok": True,
        "foto": rel_path,
        "foto_url": url_for("static", filename=rel_path)
    })

@uniforms.route("/uniformi-approfondisci")
@login_required
def uniformi_approfondisci():
    """Mostra l'anteprima delle categorie di gradi, qualifiche e onorificenze."""
    gradi = Rank.query.order_by(Rank.ordine).limit(6).all()
    qualifiche = Qualification.query.order_by(Qualification.immagine.desc()).limit(6).all()
    onorificenze = Honor.query.order_by(Honor.immagine.desc()).limit(6).all()
    sezioni = [
        {
            "titolo": "Gradi",
            "descrizione": "Scopri i gradi dell'esercito italiano.",
            "dati": gradi,
            "url": url_for(".uniformi_gradi"),
        },
        {
            "titolo": "Qualifiche e Brevetti",
            "descrizione": "Scopri le qualifiche e i brevetti dell'esercito italiano.",
            "dati": qualifiche,
            "url": url_for(".uniformi_qualifiche"),
        },
        {
            "titolo": "Onorificenze",
            "descrizione": "Scopri le onorificenze dell'esercito italiano.",
            "dati": onorificenze,
            "url": url_for(".uniformi_onorificenze"),
        }
    ]

    return render_template(
        "uniforms/uniform_details.html",
        sezioni=sezioni
    )


def _raggruppa_catalogo(modello, campo_categoria, campo_ordine):
    """Restituisce gli elementi del catalogo raggruppati per categoria in una sola query."""
    raggruppati = {}
    elementi = (
        modello.query
        .filter(campo_categoria.isnot(None))
        .order_by(campo_ordine)
        .all()
    )
    for elemento in elementi:
        categoria = getattr(elemento, campo_categoria.key)
        raggruppati.setdefault(categoria, []).append(elemento)
    return raggruppati


@uniforms.route("/uniformi_gradi")
@login_required
def uniformi_gradi():
    """Mostra tutti i gradi raggruppati per categoria."""
    specifiche = {
        "titolo": "gradi",
        "dati": _raggruppa_catalogo(Rank, Rank.categoria, Rank.ordine),
    }
    return render_template("uniforms/uniform_category.html", specifiche=specifiche)


@uniforms.route("/uniformi_qualifiche")
@login_required
def uniformi_qualifiche():
    """Mostra tutte le qualifiche raggruppate per tipologia."""
    specifiche = {
        "titolo": "qualifiche e brevetti",
        "dati": _raggruppa_catalogo(Qualification, Qualification.tipologia, Qualification.id),
    }
    return render_template("uniforms/uniform_category.html", specifiche=specifiche)


@uniforms.route("/uniformi_onorificenze")
@login_required
def uniformi_onorificenze():
    """Mostra tutte le onorificenze raggruppate per categoria."""
    specifiche = {
        "titolo": "onorificenze",
        "dati": _raggruppa_catalogo(Honor, Honor.categoria, Honor.id),
    }
    return render_template("uniforms/uniform_category.html", specifiche=specifiche)