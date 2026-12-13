/* Interazioni pannello amministrativo: blocchi carriera profilo, 'In corso', ricerca tabelle e anteprima upload. */

document.addEventListener("DOMContentLoaded", function () {

    // 1. Gestione checkbox "In corso" nei mini-form carriera
    function syncInCorso(container) {
        const cb = container.querySelector("[data-in-corso]");
        const endInput = container.querySelector("[data-date-field='data_fine']");
        if (!cb || !endInput) return;

        // Se l'incarico è ancora in corso, svuota e disabilita il campo data fine
        if (cb.checked) {
            endInput.value = "";
        }
        endInput.disabled = cb.checked;
        endInput.required = !cb.checked;
    }

    // Usa la delegazione degli eventi così funziona anche sui mini-form clonati dinamicamente
    document.addEventListener("change", function (event) {
        if (event.target.matches("[data-in-corso]")) {
            const scope = event.target.closest(".admin-career-item");
            if (scope) syncInCorso(scope);
        }
    });

    // 2. Blocchi carriera dinamici via API dedicata (usato da gestisci_iscrizione e segnalazioni)
    const builder = document.getElementById("admin-career-builder");
    const defaultContainer = document.getElementById("admin-career-items");
    const globalFeedback = document.getElementById("admin-career-global-feedback");

    // Indicizza i <template> nascosti per nome sezione (es. "Incarichi", "Corsi", ...)
    const templatesBySection = new Map();
    document.querySelectorAll("template[data-section-name]").forEach(function (tpl) {
        templatesBySection.set(tpl.dataset.sectionName, tpl);
    });

    // Attiva la gestione mini-form solo sulle pagine che contengono effettivamente i template carriera
    if (templatesBySection.size > 0) {
        // Mostra o nasconde un messaggio di esito/errore nel box indicato
        function mostraFeedback(box, messaggio, isError) {
            if (!box) return;
            box.textContent = messaggio;
            box.classList.toggle("is-error", Boolean(isError));
            box.classList.toggle("is-success", !isError);
            box.hidden = !messaggio;
        }

        // Aggiorna la lista riepilogativa in pagina dopo un salvataggio riuscito via API
        function aggiungiVoceAllaLista(sezione, descrizione) {
            const box = document.querySelector('[data-section-list="' + sezione + '"]');
            if (!box) return;
            const emptyMsg = box.querySelector("[data-empty-msg]");
            if (emptyMsg) emptyMsg.remove();

            const item = document.createElement("span");
            item.className = "admin-detail-value";
            item.textContent = "• " + descrizione;
            box.appendChild(item);

            // Incrementa il contatore visivo della sezione
            const countEl = box.querySelector("[data-section-count]");
            if (countEl) {
                countEl.textContent = String((parseInt(countEl.textContent || "0", 10) || 0) + 1);
            }
        }

        // Collega il click a tutti i pulsanti di aggiunta o modifica voce carriera
        document.querySelectorAll("[data-add-career]").forEach(function (btn) {
            btn.addEventListener("click", function () {
                // Recupera il <template> della sezione richiesta e il contenitore di destinazione
                const section = btn.dataset.addCareer;
                const tpl = templatesBySection.get(section);
                const container = btn.dataset.targetContainer
                    ? document.getElementById(btn.dataset.targetContainer)
                    : defaultContainer;
                if (!tpl || !container) return;

                // Pulisce eventuali messaggi di feedback precedenti nel box associato
                const feedbackEl = btn.dataset.feedbackBox
                    ? document.getElementById(btn.dataset.feedbackBox)
                    : globalFeedback;
                mostraFeedback(feedbackEl, "", false);

                // Clona il template (così l'originale resta riusabile) e configura API e box feedback
                const fragment = tpl.content.cloneNode(true);
                const miniForm = fragment.querySelector("form.admin-career-item");
                if (miniForm) {
                    const apiUrl = btn.dataset.careerApiUrl || builder?.dataset.careerApiUrl;
                    if (apiUrl) miniForm.dataset.careerApiUrl = apiUrl;
                    if (btn.dataset.feedbackBox) miniForm.dataset.feedbackBox = btn.dataset.feedbackBox;

                    // Se sono presenti editId e prefill, attiva la modalità "Modifica" precompilata
                    if (btn.dataset.editId && btn.dataset.prefill) {
                        // Passa target_id al backend per aggiornare la riga esistente invece di crearne una nuova
                        const hiddenId = document.createElement("input");
                        hiddenId.type = "hidden";
                        hiddenId.name = "target_id";
                        hiddenId.value = btn.dataset.editId;
                        miniForm.appendChild(hiddenId);

                        // Ripristina i valori attuali della voce nei rispettivi campi del form
                        try {
                            const prefill = JSON.parse(btn.dataset.prefill);
                            Object.entries(prefill).forEach(function ([key, val]) {
                                const field = miniForm.querySelector('[name="' + key + '"]');
                                if (!field) return;
                                if (field.type === "checkbox") {
                                    field.checked = Boolean(val);
                                } else {
                                    field.value = val ?? "";
                                }
                            });
                        } catch (_) {}

                        // Adatta il testo del pulsante di salvataggio alla modifica
                        const submitBtn = miniForm.querySelector('button[type="submit"]');
                        if (submitBtn) submitBtn.textContent = "Salva modifica";
                    }
                }

                // Inserisce il mini-form in pagina e sincronizza il campo data fine con "In corso"
                container.appendChild(fragment);
                const lastItem = container.lastElementChild;
                if (lastItem) syncInCorso(lastItem);
            });
        });

        // Consente di chiudere/rimuovere un mini-form ancora non inviato
        document.addEventListener("click", function (event) {
            const removeBtn = event.target.closest(".admin-career-remove");
            if (!removeBtn) return;
            const item = removeBtn.closest(".admin-career-item");
            if (item) item.remove();
        });

        // Intercetta il submit dei mini-form e invia i dati tramite fetch POST (FormData)
        document.addEventListener("submit", function (event) {
            const miniForm = event.target.closest("form.admin-career-item");
            if (!miniForm) return;
            const apiUrl = miniForm.dataset.careerApiUrl || builder?.dataset.careerApiUrl;
            if (!apiUrl) return;
            event.preventDefault();

            const feedbackBox = miniForm.querySelector(".admin-career-feedback");
            const outerFeedback = miniForm.dataset.feedbackBox
                ? document.getElementById(miniForm.dataset.feedbackBox)
                : globalFeedback;
            mostraFeedback(feedbackBox, "", false);

            fetch(apiUrl, {
                method: "POST",
                body: new FormData(miniForm),
            })
                .then(function (response) {
                    return response.json().then(function (data) {
                        if (!response.ok) {
                            throw new Error(data.error || "Errore durante il salvataggio.");
                        }
                        return data;
                    });
                })
                .then(function (data) {
                    // Aggiorna la vista in pagina, chiude il mini-form e mostra conferma esterna
                    aggiungiVoceAllaLista(data.sezione, data.descrizione);
                    miniForm.remove();
                    mostraFeedback(outerFeedback, "Voce aggiunta a " + data.sezione + ": " + data.descrizione, false);
                })
                .catch(function (err) {
                    mostraFeedback(feedbackBox, err.message, true);
                });
        });
    }

    // 3. Ricerca live unificata per tabelle (reggimenti e cataloghi)
    function collegaRicercaTabella(inputId, rowSelector, noResultsId, getTesto) {
        const searchInput = document.getElementById(inputId);
        const rows = Array.from(document.querySelectorAll(rowSelector));
        const noResultsRow = document.getElementById(noResultsId);
        if (!searchInput || rows.length === 0) return;

        // Filtra le righe direttamente lato client nascondendo quelle non corrispondenti
        searchInput.addEventListener("input", function () {
            const query = searchInput.value.trim().toLowerCase();
            let visible = 0;

            rows.forEach(function (row) {
                const hay = getTesto(row).toLowerCase();
                const show = !query || hay.indexOf(query) !== -1;
                row.hidden = !show;
                if (show) visible++;
            });

            if (noResultsRow) noResultsRow.hidden = visible > 0;
        });
    }

    collegaRicercaTabella("admin-catalog-search", ".admin-catalog-row", "admin-catalog-no-results", function (row) {
        return row.dataset.search || "";
    });
    collegaRicercaTabella("admin-regiments-search", ".admin-regiment-row", "admin-no-results", function (row) {
        return (row.dataset.name || "") + " " + (row.dataset.sede || "");
    });

    // 4. Anteprima upload simbolo nel form reggimento (con controlli tipo e dimensione)
    const symbolInput = document.getElementById("simbolo_file");
    const symbolPreview = document.getElementById("symbol-preview");
    const symbolPlaceholder = document.getElementById("symbol-placeholder");
    if (symbolInput && symbolPreview) {
        let previewUrl = null;
        symbolInput.addEventListener("change", function () {
            const file = symbolInput.files[0];
            if (!file) return;
            if (!file.type.startsWith("image/")) {
                alert("Seleziona un'immagine valida.");
                symbolInput.value = "";
                return;
            }
            if (file.size > 5 * 1024 * 1024) {
                alert("L'immagine non può superare 5 MB.");
                symbolInput.value = "";
                return;
            }
            // Libera l'eventuale URL temporaneo precedente prima di creare la nuova anteprima
            if (previewUrl) URL.revokeObjectURL(previewUrl);
            previewUrl = URL.createObjectURL(file);
            symbolPreview.src = previewUrl;
            symbolPreview.hidden = false;
            if (symbolPlaceholder) symbolPlaceholder.hidden = true;
        });
    }
});
