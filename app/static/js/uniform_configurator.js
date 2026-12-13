document.addEventListener("DOMContentLoaded", () => {

    // ==========================================
    // 1. ELEMENTI HTML, SVG E COSTANTI
    // ==========================================

    // Identificativi univoci (namespace XML, NON link internet) dichiarati in uniforme.svg via xmlns:inkscape / xmlns:xlink.
    // Servono a getAttributeNS() e setAttributeNS() per leggere/scrivere attributi con prefisso (inkscape:label, xlink:href).
    const NS = {
        inkscape: "http://www.inkscape.org/namespaces/inkscape",
        xlink: "http://www.w3.org/1999/xlink"
    };
    // Questi sono i titoli "personalizzati" delle categorie, per cravatta, gradi, e copricapo non ne abbiamo bisogno
    // Dizionario di "traduzione" SOLO per le categorie il cui ID tecnico nell'SVG non basta da solo.
    // Le altre categorie (copricapo, cravatta, gradi) non servono qui: vengono formattate da nomeVisualizzato().
    const TITOLI_CATEGORIE = {
        reggimento: "Appartenenza / Reparto (taschino sx)",
        comando: "Tradizionali e Ricordo (taschino dx)",
        brevetti: "Brevetti",
        corsi: "Corsi e Merito"
    };

    // Su 7 categorie totali (copricapo, cravatta, gradi + queste 4), queste sono le sole opzionali:
    // possono mancare sull'uniforme, hanno il tasto "Nessuno" e si disattivano al secondo click.
    const CATEGORIE_OPZIONALI = new Set(["brevetti", "corsi", "reggimento", "comando"]);
    const CATEGORIA_DOPPIO_SLOT = "corsi";
    const SLOT_CORSI = [
        {codice: "SX", cx: 665.5, cy: 679.5}, // Area a sinistra del bottone
        {codice: "DX", cx: 756.0, cy: 679.5}  // Area a destra del bottone
    ];

    const viewer = document.getElementById("uniforme-viewer");
    const fallback = document.getElementById("uniforme-fallback");
    const toolbar = document.querySelector(".uniforme-toolbar");
    const titolo = document.getElementById("uniforme-titolo");
    const descrizione = document.getElementById("uniforme-descrizione");
    const opzioni = document.getElementById("uniforme-opzioni");
    const pulsanteCambioFigura = document.getElementById("change-svg-button");

    function errore(messaggio) {
        // Mostra il messaggio di fallback e nasconde viewer e toolbar in caso di errore.
        console.error(messaggio);
        if (viewer) viewer.hidden = true;
        if (fallback) fallback.hidden = false;
        if (toolbar) toolbar.hidden = true;
        if (pulsanteCambioFigura) pulsanteCambioFigura.hidden = true;
    }

    if (!viewer || !titolo || !descrizione || !opzioni) {
        errore("Elementi HTML del configuratore mancanti.");
        return;
    }

    const svg = viewer.querySelector("svg");
    if (!svg) {
        errore("SVG dell'uniforme non trovato.");
        return;
    }


    // ==========================================
    // 2. FUNZIONI DI UTILITÀ SVG E TESTI
    // ==========================================

    // Controparte JS del lazy-load fatto in Python: sposta data-href in xlink:href/href
    // così il browser scarica le immagini solo quando il layer/gruppo viene attivato.
    function caricaImmaginiSvg(nodo) {
        // Carica su richiesta le immagini SVG nascoste spostando data-href in href.
        if (!nodo) return;
        // se nodo è un <image> fa [nodo], altrimenti prende tutti gli <image> interni
        const imgs = nodo.tagName && nodo.tagName.toLowerCase() === "image"
            ? [nodo]
            : Array.from(nodo.querySelectorAll("image"));
        imgs.forEach(img => {
            // Esempio pratico:
            // Prima: <image id="genio_uomo" data-href="/static/.../genio_uomo.webp" /> (non scaricata)
            // Dopo:  <image id="genio_uomo" xlink:href="/static/.../genio_uomo.webp" href="/static/.../genio_uomo.webp" /> (scaricata ora)
            const lazyHref = img.getAttribute("data-href");
            if (lazyHref) {
                img.setAttributeNS(NS.xlink, "xlink:href", lazyHref);
                img.setAttribute("href", lazyHref);
                img.removeAttribute("data-href");
            }
        });
    }

    function leggiEtichetta(elemento) {
        // Restituisce l'attributo inkscape:label di un elemento SVG.
        if (!elemento) return null;
        return elemento.getAttributeNS(NS.inkscape, "label") || elemento.getAttribute("inkscape:label");
    }

    function trovaSingoloPerEtichetta(label, contenitore = svg) {
        // Restituisce il singolo elemento SVG con la label indicata.
        const elementi = Array.from(contenitore.querySelectorAll("*")).filter(el => leggiEtichetta(el) === label);
        if (!elementi.length) {
            console.error(`Elemento "${label}" non trovato.`);
            return null;
        }
        return elementi[0];
    }

    function nomeVisualizzato(nome) {
        // Formatta un identificativo tecnico in nome leggibile (es. "grado_sinistro" -> "Grado Sinistro", "basco_aviazione" -> "Basco Aviazione").
        if (!nome) return "";
        return nome.replace(/[_-]/g, " ").replace(/\s+/g, " ").trim().replace(/\b\w/g, l => l.toUpperCase());
    }

    function titoloCategoria(id) {
        // Usa il titolo personalizzato se presente in TITOLI_CATEGORIE, altrimenti formatta l'ID (es. "copricapo" -> "Copricapo").
        return TITOLI_CATEGORIE[id] || nomeVisualizzato(id);
    }

    function elementoVisibile(elemento) {
        // Verifica se un elemento SVG è attualmente visibile.
        return getComputedStyle(elemento).display !== "none";
    }

    function chiaveOpzione(elemento) {
        // Ricava la chiave univoca di un'opzione SVG (unifica uomo/donna), Serve per i copricapi nel menu laterale.
        if (!elemento) return null;
        const dataKey = elemento.getAttribute("data-copricapo");
        if (dataKey) return dataKey;
        const label = leggiEtichetta(elemento);
        return label ? label.replace(/\s*\(donna\)\s*$/i, "").trim() : null;
    }

    function genereElemento(elemento) {
        // Ricava il genere compatibile di un elemento SVG (uomo, donna o unisex):
        // - Copricapo donna (data-genere="donna" o label "... (donna)") -> "donna"
        // - Copricapo uomo  (data-genere="uomo")                        -> "uomo"
        // - Grado / altro   (senza data-genere e senza "(donna)")       -> "unisex" (default)
        if (!elemento) return "unisex";
        const dataGenere = elemento.getAttribute("data-genere");
        if (dataGenere) return dataGenere.toLowerCase();
        return /\(donna\)\s*$/i.test(leggiEtichetta(elemento) || "") ? "donna" : "unisex";
    }

    function normalizza(nome) {
        // Normalizza un testo per confronti e ricerca (es. "Teuliè - 1° Corso" -> "teulie1corso"):
        // 1) minuscolo, 2) separa lettere e accenti (NFD), 3) rimuove gli accenti, 4) rimuove spazi e simboli.
        return (nome || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]/g, "");
    }


    // ==========================================
    // 3. LETTURA CATEGORIE, FIGURE E ZONE SVG
    // ==========================================

    const contenitoreElementi = trovaSingoloPerEtichetta("ELEMENTI_UNIFORME");
    const contenitoreAree = trovaSingoloPerEtichetta("AREE_INTERATTIVE");
    const contenitoreFigure = trovaSingoloPerEtichetta("FIGURA_BASE");

    if (!contenitoreElementi || !contenitoreAree || !contenitoreFigure) {
        errore("Uno o più gruppi principali dell'SVG non sono presenti.");
        return;
    }

    // Mappa ordinata: id_categoria -> { id, titolo, gruppo <g>, array elementi }
    const categorie = new Map();
    Array.from(contenitoreElementi.children).forEach(gruppo => {
        const id_categoria = leggiEtichetta(gruppo);
        if (!id_categoria) return;
        const elementi = Array.from(gruppo.children).filter(el => leggiEtichetta(el));
        categorie.set(id_categoria, {id: id_categoria, titolo: titoloCategoria(id_categoria), gruppo, elementi});
    });

    // Figure base uomo / donna
    const figure = Array.from(contenitoreFigure.children);
    const immagineUomo = figure.find(el => leggiEtichetta(el) === "uomo");
    const immagineDonna = figure.find(el => leggiEtichetta(el) === "donna");

    function genereFiguraAttiva() {
        // Restituisce il genere della figura attualmente visibile (uomo o donna).
        return (immagineDonna && elementoVisibile(immagineDonna)) ? "donna" : "uomo";
    }

    if (immagineUomo && immagineDonna && pulsanteCambioFigura) {
        pulsanteCambioFigura.addEventListener("click", () => {
            const uomoVisibile = elementoVisibile(immagineUomo);
            caricaImmaginiSvg(uomoVisibile ? immagineDonna : immagineUomo);
            immagineUomo.style.display = uomoVisibile ? "none" : "";
            immagineDonna.style.display = uomoVisibile ? "" : "none";
            pulsanteCambioFigura.textContent = uomoVisibile ? "Passa alla figura uomo" : "Passa alla figura donna";
            sincronizzaElementiConGenere();
        });
        pulsanteCambioFigura.textContent = elementoVisibile(immagineUomo)
            ? "Passa alla figura donna"
            : "Passa alla figura uomo";
    }

    // Zone cliccabili dentro AREE_INTERATTIVE (esclude gruppi <g>, <defs>, <clipPath>), * selettore universale
    const zone = Array.from(contenitoreAree.querySelectorAll("*"))
        .filter(el => {
            const tag = el.tagName.toLowerCase();
            return tag !== "g" && tag !== "defs" && tag !== "clippath" && leggiEtichetta(el);
        })
        .map(elemento => {
            const label = leggiEtichetta(elemento);
            elemento.classList.add("mpp-hotspot");                         // Stile CSS: cursore pointer, hover ed evidenziazione attiva
            elemento.setAttribute("tabindex", "0");                        // Rende la forma raggiungibile con il tasto Tab
            elemento.setAttribute("role", "button");                       // Identifica la forma come pulsante per gli screen reader
            elemento.setAttribute("aria-label", titoloCategoria(label));   // Nome leggibile letto dagli screen reader (es. "Grado Sinistro")
            elemento.setAttribute("aria-pressed", "false");                // Stato premuto/selezionato ("true" quando la zona è attiva)
            // Oggetto salvato in `zone`: `gruppo` prende la parte prima di "_" (es. "grado_sinistro" -> "grado") per collegarsi a "gradi"
            return {elemento, label, nome: titoloCategoria(label), gruppo: normalizza(label.split("_")[0])};
        });

    function categoriaDellaZona(zona) {
        // Restituisce la categoria associata a una zona interattiva (gestisce singolari/plurali).
        const gruppoZona = normalizza(zona.gruppo);                           // Es. "grado_sinistro" -> "grado"
        for (const [id] of categorie) {                                       // [id] estrae solo la chiave dalla Map categorie
            const varianti = [normalizza(id)];                                // Parte dal nome esatto (es. ["gradi"])
            if (id.endsWith("i")) varianti.push(normalizza(id.slice(0, -1) + "o")); // Plurale maschile -i -> -o ("gradi" -> "grado")
            if (id.endsWith("e")) varianti.push(normalizza(id.slice(0, -1) + "a")); // Plurale femminile -e -> -a ("spalline" -> "spallina")
            if (varianti.includes(gruppoZona)) return id;                     // Trovata corrispondenza: restituisce l'ID categoria
        }
        return null;                                                          // Nessuna categoria collegata a questa zona
    }


    // ==========================================
    // 4. STATO SELEZIONE E APPLICAZIONE LAYER
    // ==========================================

    let categoriaAttiva = null;
    let zonaAttiva = null;
    let corsiSelezionati = [];

    // Precauzione difensiva: salva il display CSS originale (es. "inline", "block" o "") prima di mettere "none",
    // così al ripristino ogni layer torna al suo stile nativo di Inkscape (WeakMap evita memory leak sui nodi DOM).
    const displayOriginale = new WeakMap();
    categorie.forEach(cat => {
        cat.elementi.forEach(el => {
            const disp = el.style.display;
            displayOriginale.set(el, disp === "none" ? "" : disp);
        });
    });

    // Se all'apertura qualche distintivo di "corsi" è già visibile nell'SVG,
    // lo registra in corsiSelezionati (al massimo 2, cioè SLOT_CORSI.length = SX e DX).
    const catCorsiInit = categorie.get(CATEGORIA_DOPPIO_SLOT);              // Recupera la categoria "corsi"
    if (catCorsiInit) {
        corsiSelezionati = catCorsiInit.elementi
            .filter(el => elementoVisibile(el))                             // Tiene solo i corsi già visibili
            .slice(0, SLOT_CORSI.length);                                   // Limita al numero massimo di slot (2)
    }

    function aggiornaZoneAttive() {
        // Aggiorna l'evidenziazione delle zone corrispondenti alla categoria attiva.
        zone.forEach(zona => {
            const attiva = categoriaAttiva ? categoriaDellaZona(zona) === categoriaAttiva : zonaAttiva === zona;
            zona.elemento.classList.toggle("is-active", Boolean(attiva));
            zona.elemento.setAttribute("aria-pressed", String(Boolean(attiva)));
        });
    }

    function elementoSelezionato(categoria) {
        // Restituisce l'elemento attualmente visibile nella categoria indicata.
        return categoria.elementi.find(el => elementoVisibile(el)) || null;
    }

    function risolviElementoPerGenere(categoria, chiave) {
        // Trova l'elemento della categoria corrispondente a chiave e genere attivo.
        const genere = genereFiguraAttiva();
        const candidati = categoria.elementi.filter(el => chiaveOpzione(el) === chiave);
        if (!candidati.length) return null;
        return candidati.find(el => genereElemento(el) === genere)
            || candidati.find(el => genereElemento(el) === "unisex")
            || candidati[0];
    }

    function sincronizzaElementiConGenere() {
        // Aggiorna tutti i layer attivi quando cambia il genere della figura (ad esempio i copricapi).
        categorie.forEach((categoria, categoryId) => {
            // Verifica con .some() se almeno un elemento della categoria è "uomo" o "donna" (non "unisex")
            const haVarianti = categoria.elementi.some(el => ["uomo", "donna"].includes(genereElemento(el)));
            if (!haVarianti) return;
            const attivo = elementoSelezionato(categoria);
            if (!attivo) return;
            const target = risolviElementoPerGenere(categoria, chiaveOpzione(attivo));
            if (target && target !== attivo) applicaElemento(categoryId, target);
        });
    }

    function aggiornaDisposizioneCorsi() {
        // Posiziona i corsi selezionati nei due slot ai lati del bottone.
        const categoria = categorie.get(CATEGORIA_DOPPIO_SLOT);
        if (!categoria) return;
        categoria.elementi.forEach(el => {
            el.style.display = "none";
        }); // Nasconde tutti i corsi prima di riposizionare

        corsiSelezionati.forEach((el, idx) => {
            const slot = SLOT_CORSI[idx];                                // idx 0 -> SX, idx 1 -> DX
            if (!slot) return;
            caricaImmaginiSvg(el);                                       // Carica l'immagine se era in data-href
            const w = parseFloat(el.getAttribute("width")) || 0;
            const h = parseFloat(el.getAttribute("height")) || 0;
            if (w > 0 && h > 0) {
                // Centra l'immagine su (cx, cy): in SVG (x, y) è l'angolo in alto a sinistra
                el.setAttribute("x", (slot.cx - w / 2).toFixed(4));
                el.setAttribute("y", (slot.cy - h / 2).toFixed(4));
            }
            el.style.display = displayOriginale.get(el) ?? "";           // Mostra il distintivo nello slot calcolato
        });
    }

    function applicaElemento(categoryId, elementoScelto) {
        // Attiva l'elemento scelto nella categoria e aggiorna l'SVG.
        const categoria = categorie.get(categoryId);
        if (!categoria) return;

        // Categoria corsi: massimo 2 distintivi (SX e DX del bottone)
        if (categoryId === CATEGORIA_DOPPIO_SLOT) {
            if (elementoScelto === null) {
                corsiSelezionati = [];                                   // Click su "Nessuno": svuota entrambi gli slot
            } else {
                const target = typeof elementoScelto === "string"
                    ? risolviElementoPerGenere(categoria, elementoScelto)   // può essere string(nel caso di copricapi uomo e donna)
                    : elementoScelto;                                       // oppure un nodo svg se un link diretto
                if (!target) return;
                const idx = corsiSelezionati.indexOf(target);               //controlla se è già selezionato
                if (idx !== -1) corsiSelezionati.splice(idx, 1);         // Secondo click sullo stesso corso: lo rimuove
                else if (corsiSelezionati.length < SLOT_CORSI.length) corsiSelezionati.push(target); // Slot libero: aggiunge
                else corsiSelezionati[SLOT_CORSI.length - 1] = target;   // Già 2 corsi attivi: sostituisce il 2° slot (DX)
            }
            aggiornaDisposizioneCorsi();                                 // Aggiorna l'SVG
            aggiornaPulsantiCategoria(categoryId);                       // Sincronizza l'evidenziazione dei pulsanti nella sidebar
            return;
        }

        // Per le altre categorie: elementoScelto può essere null ("Nessuno"), una chiave stringa (es. "genio") o un nodo SVG
        const target = elementoScelto === null
            ? null
            : (typeof elementoScelto === "string" ? risolviElementoPerGenere(categoria, elementoScelto) : elementoScelto);
        if (elementoScelto !== null && !target) return;

        // Nelle categorie opzionali un secondo click sullo stesso elemento lo disattiva, come il click su "Nessuno"
        const disattiva = target === null || (CATEGORIE_OPZIONALI.has(categoryId) && elementoSelezionato(categoria) === target);
        categoria.elementi.forEach(el => {
            if (!disattiva && el === target) {
                caricaImmaginiSvg(el);
                el.style.display = displayOriginale.get(el) ?? "";       // Mostra solo l'elemento scelto
            } else {
                el.style.display = "none";                               // Nasconde tutti gli altri della categoria
            }
        });
        aggiornaPulsantiCategoria(categoryId);                           // Sincronizza classe .is-selected e aria-pressed nella sidebar
    }


    // ==========================================
    // 5. PANNELLO LATERALE ED EVENTI UI
    // ==========================================

    function aggiornaPulsantiCategoria(categoryId) {
        // Aggiorna l'evidenziazione (.is-selected) dei pulsanti nella sidebar in base a ciò che è attivo sull'SVG.
        const categoria = categorie.get(categoryId);
        if (!categoria) return;

        // Prende tutti i pulsanti opzione attualmente visibili nella sidebar (incluso "Nessuno").
        // Nota: nei data-* HTML esistono solo stringhe (non null), quindi "Nessuno" ha data-elemento-svg="__nessuno__".
        const pulsanti = opzioni.querySelectorAll("[data-elemento-svg]");

        if (categoryId === CATEGORIA_DOPPIO_SLOT) {
            // Caso "corsi" (max 2 slot): l'elenco attivo sta nell'array corsiSelezionati [0 = SX, 1 = DX].
            pulsanti.forEach(pulsante => {
                const isNessuno = pulsante.dataset.elementoSvg === "__nessuno__";
                // Per ogni pulsante: cerca se l'ID del pulsante è in corsiSelezionati: torna 0 (SX), 1 (DX), oppure -1 (non attivo o pulsante nessuno).
                const slotIdx = isNessuno ? -1 : corsiSelezionati.findIndex(el => el.id === pulsante.dataset.elementoSvg);
                // "Nessuno" è attivo se non c'è nessun corso (length === 0); un corso è attivo se trovato (slotIdx !== -1).
                const sel = isNessuno ? corsiSelezionati.length === 0 : slotIdx !== -1;

                // Se il corso è attivo, segna sul pulsante "SX" o "DX" (data-slot); altrimenti lo rimuove.
                if (sel && SLOT_CORSI[slotIdx]) pulsante.dataset.slot = SLOT_CORSI[slotIdx].codice;
                else pulsante.removeAttribute("data-slot");

                pulsante.classList.toggle("is-selected", sel);                  // Evidenzia/disevidenzia il pulsante
                pulsante.setAttribute("aria-pressed", String(sel));            // Aggiorna stato ("true"/"false") per screen reader
            });
            return;
        }

        // Caso categorie a scelta singola (gradi, copricapo, brevetti, cravatta, reggimento, comando):
        // 1) Trova l'unico layer visibile sull'SVG (null se nessuno è attivo).
        const attivo = elementoSelezionato(categoria);
        // 2) Ricava la chiave comune se c'è variante uomo/donna (es. genio_uomo / genio_donna -> "genio").
        const chiaveAttiva = attivo ? chiaveOpzione(attivo) : null;

        pulsanti.forEach(pulsante => {
            const isNessuno = pulsante.dataset.elementoSvg === "__nessuno__";
            // Decide se questo pulsante deve risultare selezionato (`sel = true/false`):
            // - se è "Nessuno": è attivo quando sull'SVG non c'è nulla di acceso (!attivo);
            // - se ha data-opzione-chiave (es. copricapo): confronta la chiave comune ("genio" === "genio");
            // - altrimenti (categorie unisex): confronta direttamente l'ID del pulsante con attivo.id.
            const sel = isNessuno
                ? !attivo
                : Boolean(attivo) && (pulsante.dataset.opzioneChiave
                ? pulsante.dataset.opzioneChiave === chiaveAttiva
                : pulsante.dataset.elementoSvg === attivo.id);

            pulsante.classList.toggle("is-selected", sel);                  // Evidenzia/disevidenzia il pulsante
            pulsante.setAttribute("aria-pressed", String(sel));            // Aggiorna stato ("true"/"false") per screen reader
        });
    }

    function creaPulsanteTorna() {
        // Crea il pulsante per tornare alla lista principale delle categorie.
        const torna = document.createElement("button");
        torna.type = "button";
        torna.className = "uniforme-torna-categorie";
        torna.textContent = "← Tutte le categorie";
        torna.addEventListener("click", event => {
            event.stopPropagation();
            mostraCategorie();
        });
        opzioni.appendChild(torna);
    }

    function creaOpzioni(categoryId) {
        // Crea i pulsanti di selezione e la barra di ricerca per una categoria.
        const categoria = categorie.get(categoryId);
        if (!categoria) return;

        if (!categoria.elementi.length) {
            const placeholder = document.createElement("div");
            placeholder.className = "uniforme-placeholder";
            placeholder.textContent = "Nessuna opzione disponibile in questa categoria.";
            opzioni.appendChild(placeholder);
            return;
        }

        const griglia = document.createElement("div");
        griglia.className = `${categoryId}-grid uniforme-opzioni-grid`;

        if (categoria.elementi.length > 10) {
            const barraRicerca = document.createElement("input");
            barraRicerca.type = "search";
            barraRicerca.className = "uniforme-search-input";
            barraRicerca.placeholder = `Cerca in ${categoria.titolo}...`;
            barraRicerca.setAttribute("aria-label", `Cerca in ${categoria.titolo}`);
            // Evita che il click "risalga" fino a document (event bubbling) e attivi la chiusura/reset della sidebar
            barraRicerca.addEventListener("click", e => e.stopPropagation());
            barraRicerca.addEventListener("input", () => {
                const q = normalizza(barraRicerca.value);
                griglia.querySelectorAll("[data-elemento-svg]").forEach(btn => {
                    if (btn.dataset.elementoSvg === "__nessuno__") {
                        btn.style.display = "";
                        return;
                    }
                    btn.style.display = (!q || normalizza(btn.textContent).includes(q)) ? "" : "none";
                });
            });
            opzioni.appendChild(barraRicerca);
        }

        function aggiungiPulsante(testo, dataId, chiaveGenere, onClick) {
            // Helper interno per creare un singolo pulsante opzione nella griglia.
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = `${categoryId}-option uniforme-opzione`;
            btn.dataset.elementoSvg = dataId;
            if (chiaveGenere) btn.dataset.opzioneChiave = chiaveGenere;
            btn.textContent = testo;
            btn.addEventListener("click", e => {
                e.stopPropagation();
                onClick();
            });
            griglia.appendChild(btn);
        }

        if (CATEGORIE_OPZIONALI.has(categoryId)) {
            aggiungiPulsante("Nessuno", "__nessuno__", null, () => applicaElemento(categoryId, null));
        }

        // Verifica se almeno un elemento ha variante uomo/donna per unificare la coppia in un solo pulsante
        const haVariantiGenere = categoria.elementi.some(el => ["uomo", "donna"].includes(genereElemento(el)));
        const chiaviViste = new Set();

        categoria.elementi.forEach(elemento => {
            const label = leggiEtichetta(elemento);
            if (!label) return;

            if (haVariantiGenere) {
                const chiave = chiaveOpzione(elemento);
                if (!chiave || chiaviViste.has(chiave)) return;
                chiaviViste.add(chiave);
                aggiungiPulsante(nomeVisualizzato(chiave), chiave, chiave, () => applicaElemento(categoryId, chiave));
            } else {
                const testo = CATEGORIE_OPZIONALI.has(categoryId) ? label : nomeVisualizzato(label);
                aggiungiPulsante(testo, elemento.id || label, null, () => applicaElemento(categoryId, elemento));
            }
        });

        opzioni.appendChild(griglia);
        aggiornaPulsantiCategoria(categoryId);
    }

    function mostraCategoria(categoryId) {
        // Apre una categoria nel pannello laterale e ne mostra le opzioni.
        const categoria = categorie.get(categoryId);
        if (!categoria) return;
        categoriaAttiva = categoryId;
        zonaAttiva = null;
        titolo.textContent = categoria.titolo;
        descrizione.textContent = categoryId === CATEGORIA_DOPPIO_SLOT
            ? "Puoi applicare fino a 2 corsi: il primo viene posizionato automaticamente a sinistra del bottone e il secondo a destra."
            : `Seleziona un elemento ${categoria.titolo} da applicare.`;
        aggiornaZoneAttive();
        opzioni.innerHTML = "";
        creaPulsanteTorna();
        creaOpzioni(categoryId);
    }

    function selezionaZona(zona) {
        // Seleziona una zona interattiva e apre la relativa categoria (o mostra avviso se non collegata).
        const categoryId = categoriaDellaZona(zona);
        if (categoryId) {
            mostraCategoria(categoryId);
            return;
        }
        categoriaAttiva = null;
        zonaAttiva = zona;
        titolo.textContent = zona.nome;
        descrizione.textContent = "Zona individuata direttamente nel file SVG.";
        aggiornaZoneAttive();
        opzioni.innerHTML = "";
        creaPulsanteTorna();
        const placeholder = document.createElement("div");
        placeholder.className = "uniforme-placeholder";
        placeholder.textContent = "Questa zona non ha ancora un gruppo di opzioni associato nell'SVG.";
        opzioni.appendChild(placeholder);
    }

    function mostraCategorie() {
        // Mostra l'elenco delle categorie disponibili nel pannello laterale.
        categoriaAttiva = null;
        zonaAttiva = null;
        titolo.textContent = "Uniforme ordinaria";
        descrizione.textContent = "Seleziona una categoria oppure una zona della figura.";
        aggiornaZoneAttive();
        opzioni.innerHTML = "";

        const griglia = document.createElement("div");
        griglia.className = "uniforme-categorie";
        categorie.forEach(categoria => {
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "uniforme-categoria";
            btn.textContent = categoria.titolo;
            btn.dataset.categoria = categoria.id;
            btn.addEventListener("click", e => {
                e.stopPropagation();
                mostraCategoria(categoria.id);
            });
            griglia.appendChild(btn);
        });
        opzioni.appendChild(griglia);
    }

    zone.forEach(zona => {
        zona.elemento.addEventListener("mouseenter", () => zona.elemento.classList.add("is-hover"));
        zona.elemento.addEventListener("mouseleave", () => zona.elemento.classList.remove("is-hover"));
        zona.elemento.addEventListener("click", e => {
            e.stopPropagation();
            selezionaZona(zona);
        });
    });

    // Click fuori dalle zone dell'SVG e fuori dalla sidebar: chiude la categoria aperta e torna alla lista principale
    document.addEventListener("click", event => {
        if (!event.target.closest("#uniforme-viewer .mpp-hotspot") && !event.target.closest(".uniformi-sidebar")) {
            mostraCategorie();
        }
    });


    // ==========================================
    // 6. INIZIALIZZAZIONE
    // ==========================================

    sincronizzaElementiConGenere();
    mostraCategorie();

});
