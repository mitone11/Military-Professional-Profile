document.addEventListener("DOMContentLoaded", () => {

    // ==========================================
    // 1. RIFERIMENTI HTML E STATO INIZIALE
    // ==========================================

    const viewer = document.getElementById("uniforme-viewer");
    const pulsanteEsportaJpg = document.getElementById("export-jpg-button");
    const pulsanteFotoProfilo = document.getElementById("set-profile-photo-button");
    const feedbackAzione = document.getElementById("uniforme-action-feedback");

    // Se l'SVG non è presente nella pagina, interrompiamo lo script.
    const svg = viewer ? viewer.querySelector("svg") : null;
    if (!svg) return;

    // Tiene traccia del timer attivo per chiudere il banner di feedback dopo 4,5 secondi.
    let timerFeedback = null;


    // ==========================================
    // 2. FUNZIONI DI UTILITÀ
    // ==========================================

    function elementoVisibile(elemento) {
        // Risale dall'elemento fino all'<svg>: è visibile solo se né lui né i suoi gruppi padri hanno display: none.
        for (let nodo = elemento; nodo && nodo !== svg; nodo = nodo.parentElement) {
            if (getComputedStyle(nodo).display === "none") return false;
        }
        return true;
    }

    function genereFiguraAttiva() {
        // Cerca nell'SVG il layer etichettato "donna" per capire quale figura è attiva (serve solo per il nome file JPG).
        const donna = Array.from(svg.querySelectorAll("*")).find(
            el => el.getAttribute("inkscape:label") === "donna"
        );
        return (donna && elementoVisibile(donna)) ? "donna" : "uomo";
    }

    function mostraFeedbackAzione(messaggio, isError = false) {
        // Mostra il banner di stato sotto la toolbar (verde di default, rosso se isError = true) e lo nasconde dopo 4,5s.
        if (!feedbackAzione) return;
        feedbackAzione.textContent = messaggio;
        feedbackAzione.classList.toggle("is-error", Boolean(isError));
        feedbackAzione.hidden = false;
        // Se c'era già un timer in corso da un click precedente, lo annulliamo per evitare chiusure anticipate.
        if (timerFeedback) clearTimeout(timerFeedback);
        timerFeedback = setTimeout(() => { feedbackAzione.hidden = true; }, 4500);
    }

    function caricaImmagine(url) {
        // new Image() è asincrono (usa onload/onerror invece delle Promise): anche da cache, JS non aspetta la decodifica.
        // Avvolgerlo in new Promise() permette a Promise.all() di attendere tutte le immagini prima di disegnarle sul canvas.
        return new Promise((resolve, reject) => {
            const img = new Image();
            img.onload = () => resolve(img);
            img.onerror = () => reject(new Error("Errore caricamento immagine: " + url));
            img.src = url;
        });
    }


    // ==========================================
    // 3. DISEGNO DIRETTO SU <CANVAS> -> JPEG
    // ==========================================

    function renderUniformeJpegBlob({ portraitCrop = false } = {}) {
        // Disegna direttamente su <canvas> le sole <image> visibili dell'SVG.

        // 1) Raccogliamo tutte le <image> effettivamente visibili nell'SVG, nell'ordine esatto di sovrapposizione.
        const immaginiVisibili = Array.from(svg.querySelectorAll("image"))
            .filter(imgEl => elementoVisibile(imgEl))
            .map(imgEl => ({
                imgEl,
                // In SVG .href è un oggetto SVGAnimatedString (.baseVal); se vuoto ripiega su xlink:href o href
                url: imgEl.href?.baseVal || imgEl.getAttribute("xlink:href") || imgEl.getAttribute("href")
            }))
            .filter(item => Boolean(item.url));

        // 2) Carichiamo in parallelo le sole immagini visibili (di solito 3-7 file, già in cache).
        return Promise.all(
            immaginiVisibili.map(item => caricaImmagine(item.url).then(img => ({ imgEl: item.imgEl, img })))
        ).then((caricate) => {
            // 3) Calcoliamo l'area da esportare (viewBox):
            //    - portraitCrop = false (Esporta JPG): figura intera (es. 1086x1448).
            //    - portraitCrop = true  (Foto profilo): ritaglio mezzobusto (846x980 centrato su testa e busto).
            const vb = svg.viewBox?.baseVal?.width > 0 ? svg.viewBox.baseVal : { x: 0, y: 0, width: 1086, height: 1448 };
            let outX = vb.x, outY = vb.y, outW = vb.width, outH = vb.height;
            if (portraitCrop) {
                outX = 120;
                outY = Math.min(vb.y, -40);
                outW = 846;
                outH = 980;
            }

            // 4) Creiamo il <canvas> e riempiamo lo sfondo di bianco (il JPG non supporta la trasparenza).
            const canvas = document.createElement("canvas");
            canvas.width = Math.round(outW);
            canvas.height = Math.round(outH);
            const ctx = canvas.getContext("2d");
            ctx.fillStyle = "#ffffff";
            ctx.fillRect(0, 0, canvas.width, canvas.height);

            // Matrice inversa dell'<svg>: serve a convertire le coordinate sullo schermo in coordinate SVG reali.
            const svgInv = svg.getScreenCTM().inverse();

            // 5) Disegniamo ogni immagine visibile nella sua posizione/scala esatta (tutti gli <image> in uniforme.svg hanno preserveAspectRatio="none").
            caricate.forEach(({ imgEl, img }) => {
                const x = parseFloat(imgEl.getAttribute("x")) || 0;
                const y = parseFloat(imgEl.getAttribute("y")) || 0;
                const w = parseFloat(imgEl.getAttribute("width")) || img.naturalWidth;
                const h = parseFloat(imgEl.getAttribute("height")) || img.naturalHeight;

                // Applica la matrice del layer (es. scala/spostamento dei gradi) spostata rispetto all'origine (outX, outY).
                const m = svgInv.multiply(imgEl.getScreenCTM());
                ctx.setTransform(m.a, m.b, m.c, m.d, m.e - outX, m.f - outY);
                ctx.drawImage(img, x, y, w, h);
            });

            // 6) Converte il canvas in un Blob (file JPEG binario in RAM) a qualità 0.9 (90%: dettagli nitidi ma file leggero).
            //    toBlob usa una callback (b => ...): se b è valido fa resolve(b), se null fa reject().
            return new Promise((resolve, reject) => {
                canvas.toBlob(b => (b ? resolve(b) : reject(new Error("Errore conversione JPG."))), "image/jpeg", 0.9);
            });
        });
    }


    // ==========================================
    // 4. EVENTI SUI PULSANTI (DOWNLOAD E PROFILO)
    // ==========================================

    if (pulsanteEsportaJpg) {
        pulsanteEsportaJpg.addEventListener("click", e => {
            e.stopPropagation();

            renderUniformeJpegBlob({ portraitCrop: false })
                .then((blob) => {
                    // Creiamo un link <a download> temporaneo in memoria e lo clicchiamo via JS per avviare il download.
                    const url = URL.createObjectURL(blob);
                    const a = document.createElement("a");
                    a.href = url;
                    a.download = `uniforme_${genereFiguraAttiva()}.jpg`;
                    a.click();
                    // Diamo 1 secondo al browser per avviare il download prima di liberare l'URL dalla memoria.
                    setTimeout(() => URL.revokeObjectURL(url), 1000);
                    mostraFeedbackAzione("Immagine JPG esportata con successo.");
                })
                .catch((error) => {
                    console.error("Errore esportazione JPG:", error);
                    mostraFeedbackAzione("Impossibile esportare l'immagine JPG.", true);
                });
        });
    }

    function salvaFotoProfilo(endpoint, blob) {
        // Invia il file JPG al server Flask
        const formData = new FormData();
        formData.append("foto", blob, "uniforme_profilo.jpg");

        fetch(endpoint, { method: "POST", body: formData })
            .then((response) => {
                if (!response.ok) {
                    throw new Error("Errore nella richiesta: " + response.status);
                }
                return response.json();
            })
            .then((data) => {
                if (!data.ok) {
                    throw new Error(data.error || "Errore nel salvataggio della foto profilo.");
                }
                mostraFeedbackAzione("Foto profilo aggiornata con l'uniforme creata!");
            })
            .catch((error) => {
                console.error("Errore aggiornamento foto profilo:", error);
                mostraFeedbackAzione(error.message || "Errore nel salvataggio della foto profilo.", true);
            });
    }

    if (pulsanteFotoProfilo) {
        pulsanteFotoProfilo.addEventListener("click", e => {
            e.stopPropagation();
            const endpoint = pulsanteFotoProfilo.dataset.endpoint; // URL Flask letto da data-endpoint in HTML
            if (!endpoint) return;

            renderUniformeJpegBlob({ portraitCrop: true })
                .then((blob) => {
                    salvaFotoProfilo(endpoint, blob);
                })
                .catch((error) => {
                    console.error("Errore generazione foto profilo:", error);
                    mostraFeedbackAzione(error.message || "Errore nel salvataggio della foto profilo.", true);
                });
        });
    }

});
