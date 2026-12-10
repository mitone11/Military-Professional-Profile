/* Interazioni pannello amministrativo: blocchi carriera profilo, 'In corso' e ricerca cataloghi. */

document.addEventListener("DOMContentLoaded", function () {

    // 1. Gestione checkbox "In corso" nei mini-form carriera
    function syncInCorso(container) {
        const cb = container.querySelector("[data-in-corso]");
        const endInput = container.querySelector("[data-date-field='data_fine']");
        if (!cb || !endInput) return;

        if (cb.checked) {
            endInput.value = "";
        }
        endInput.disabled = cb.checked;
        endInput.required = !cb.checked;
    }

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
    const templatesBySection = new Map();
    document.querySelectorAll("template[data-section-name]").forEach(function (tpl) {
        templatesBySection.set(tpl.dataset.sectionName, tpl);
    });

    if (templatesBySection.size > 0) {
        function mostraFeedback(box, messaggio, isError) {
            if (!box) return;
            box.textContent = messaggio;
            box.classList.toggle("is-error", Boolean(isError));
            box.classList.toggle("is-success", !isError);
            box.hidden = !messaggio;
        }

        function aggiungiVoceAllaLista(sezione, descrizione) {
            const box = document.querySelector('[data-section-list="' + sezione + '"]');
            if (!box) return;
            const emptyMsg = box.querySelector("[data-empty-msg]");
            if (emptyMsg) emptyMsg.remove();

            const item = document.createElement("span");
            item.className = "admin-detail-value";
            item.textContent = "• " + descrizione;
            box.appendChild(item);

            const countEl = box.querySelector("[data-section-count]");
            if (countEl) {
                countEl.textContent = String((parseInt(countEl.textContent || "0", 10) || 0) + 1);
            }
        }

        document.querySelectorAll("[data-add-career]").forEach(function (btn) {
            btn.addEventListener("click", function () {
                const section = btn.dataset.addCareer;
                const tpl = templatesBySection.get(section);
                const container = btn.dataset.targetContainer
                    ? document.getElementById(btn.dataset.targetContainer)
                    : defaultContainer;
                if (!tpl || !container) return;

                const feedbackEl = btn.dataset.feedbackBox
                    ? document.getElementById(btn.dataset.feedbackBox)
                    : globalFeedback;
                mostraFeedback(feedbackEl, "", false);

                const fragment = tpl.content.cloneNode(true);
                const miniForm = fragment.querySelector("form.admin-career-item");
                if (miniForm) {
                    const apiUrl = btn.dataset.careerApiUrl || builder?.dataset.careerApiUrl;
                    if (apiUrl) miniForm.dataset.careerApiUrl = apiUrl;
                    if (btn.dataset.feedbackBox) miniForm.dataset.feedbackBox = btn.dataset.feedbackBox;

                    if (btn.dataset.editId && btn.dataset.prefill) {
                        const hiddenId = document.createElement("input");
                        hiddenId.type = "hidden";
                        hiddenId.name = "target_id";
                        hiddenId.value = btn.dataset.editId;
                        miniForm.appendChild(hiddenId);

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

                        const submitBtn = miniForm.querySelector('button[type="submit"]');
                        if (submitBtn) submitBtn.textContent = "Salva modifica";
                    }
                }

                container.appendChild(fragment);
                const lastItem = container.lastElementChild;
                if (lastItem) syncInCorso(lastItem);
            });
        });

        document.addEventListener("click", function (event) {
            const removeBtn = event.target.closest(".admin-career-remove");
            if (!removeBtn) return;
            const item = removeBtn.closest(".admin-career-item");
            if (item) item.remove();
        });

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

    // 4. Anteprima upload simbolo nel form reggimento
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
            if (previewUrl) URL.revokeObjectURL(previewUrl);
            previewUrl = URL.createObjectURL(file);
            symbolPreview.src = previewUrl;
            symbolPreview.hidden = false;
            if (symbolPlaceholder) symbolPlaceholder.hidden = true;
        });
    }
});
