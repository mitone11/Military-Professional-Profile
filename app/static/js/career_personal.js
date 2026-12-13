/* Logica della pagina personale carriera: modale segnalazione, fetch voci e validazione allegati. */

// Riferimenti agli elementi della modale, del form e dei controlli allegati
const modal = document.getElementById("report-modal");
const closeBtn = modal?.querySelector(".career-modal-close");
const openButtons = document.querySelectorAll(".career-report-button");
const form = document.getElementById("report-form");
const sezioneInput = document.getElementById("report-sezione");
const sezioneLabel = document.getElementById("report-sezione-label");
const tipoSelect = document.getElementById("report-tipo");
const datoGroup = document.getElementById("report-dato-group");
const datoSelect = document.getElementById("report-dato");
const fileInput = document.getElementById("report-attachments");
const fileListBox = document.getElementById("report-file-list");
const errorBox = document.getElementById("report-file-error");

// Limiti e URL API letti dagli attributi data-* generati da Flask/Config
const maxFiles = parseInt(form?.dataset.maxFiles || "3", 10);
const allowedExt = (form?.dataset.allowedExtensions || "").split(",").filter(Boolean);
const maxBytes = parseInt(form?.dataset.maxFileSize || "0", 10);
const vociBaseUrl = form?.dataset.vociUrl || "/api/mia-carriera/voci";

// Mostra o nasconde il messaggio di errore relativo agli allegati
function mostraErroreFile(msg) {
    if (!errorBox) return;
    errorBox.textContent = msg;
    errorBox.hidden = !msg;
}

// Elenca in modo sicuro (textContent) i file selezionati dall'utente
function mostraListaFile(files) {
    if (!fileListBox) return;
    fileListBox.innerHTML = "";
    if (!files || files.length === 0) {
        fileListBox.hidden = true;
        return;
    }
    files.forEach(function (file) {
        const item = document.createElement("div");
        item.className = "aggiunta-file-item";
        const nome = document.createElement("span");
        nome.textContent = file.name;
        item.appendChild(nome);
        fileListBox.appendChild(item);
    });
    fileListBox.hidden = false;
}

// Nasconde e resetta la select dei dati esistenti (usata solo per segnalazioni di tipo "aggiunta")
function nascondiVoci() {
    if (!datoGroup || !datoSelect) return;
    datoGroup.hidden = true;
    datoSelect.required = false;
    datoSelect.innerHTML = '<option value="">Seleziona il dato...</option>';
}

// Ripristina il form di segnalazione allo stato pulito iniziale
function resetFormSegnalazione() {
    if (form) form.reset();
    nascondiVoci();
    mostraListaFile([]);
    mostraErroreFile("");
}

// Apre la modale preimpostando la sezione da cui è partito il click e blocca lo scroll sotto
function apriForm(sezione) {
    if (!modal) return;
    resetFormSegnalazione();
    if (sezioneInput) sezioneInput.value = sezione;
    if (sezioneLabel) sezioneLabel.textContent = sezione;
    modal.style.display = "flex";
    modal.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";
}

// Chiude la modale, ripristina lo scroll della pagina e svuota i campi
function chiudiForm() {
    if (!modal) return;
    modal.style.display = "none";
    modal.setAttribute("aria-hidden", "true");
    document.body.style.overflow = "";
    resetFormSegnalazione();
}

// Carica via fetch le voci attuali della sezione per permettere di indicare il dato da correggere
function caricaVociSezione(sezione) {
    if (!datoGroup || !datoSelect || !sezione) return;
    datoGroup.hidden = false;
    datoSelect.required = false;
    datoSelect.innerHTML = '<option value="">Caricamento dati...</option>';

    fetch(vociBaseUrl + "?sezione=" + encodeURIComponent(sezione))
        .then(function (response) {
            if (!response.ok) {
                throw new Error("Errore nella richiesta: " + response.status);
            }
            return response.json();
        })
        .then(function (data) {
            const voci = data.voci || [];
            datoSelect.innerHTML = "";
            if (voci.length === 0) {
                const opt = document.createElement("option");
                opt.value = "";
                opt.textContent = "Nessun dato presente in questa sezione";
                datoSelect.appendChild(opt);
                datoSelect.required = false;
                return;
            }

            const placeholder = document.createElement("option");
            placeholder.value = "";
            placeholder.textContent = "Seleziona il dato da correggere...";
            datoSelect.appendChild(placeholder);

            voci.forEach(function (voce) {
                const opt = document.createElement("option");
                opt.value = voce.id;
                opt.textContent = voce.etichetta;
                datoSelect.appendChild(opt);
            });
            datoSelect.required = true;
        })
        .catch(function () {
            datoSelect.innerHTML = '<option value="">Impossibile caricare i dati della sezione</option>';
            datoSelect.required = false;
        });
}

// Apertura modale dai pulsanti "Segnala errore o dato mancante" di ogni sezione
openButtons.forEach(function (btn) {
    btn.addEventListener("click", function () {
        apriForm(btn.dataset.sezione || "");
    });
});

// Chiusura modale da pulsante X, click sullo sfondo o tasto Escape
if (closeBtn) {
    closeBtn.addEventListener("click", chiudiForm);
}

if (modal) {
    modal.addEventListener("click", function (event) {
        if (event.target === modal) chiudiForm();
    });
}

document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && modal && modal.style.display === "flex") {
        chiudiForm();
    }
});

// Mostra e popola la tendina "Dato interessato" solo quando il tipo scelto è "correzione"
if (tipoSelect) {
    tipoSelect.addEventListener("change", function () {
        if (tipoSelect.value === "correzione") {
            caricaVociSezione(sezioneInput?.value || "");
        } else {
            nascondiVoci();
        }
    });
}

// Validazione immediata lato client di numero, estensione e dimensione degli allegati
if (fileInput) {
    fileInput.addEventListener("change", function () {
        mostraErroreFile("");
        mostraListaFile([]);
        const files = Array.from(fileInput.files || []);
        if (files.length > maxFiles) {
            mostraErroreFile("Puoi allegare al massimo " + maxFiles + " file.");
            fileInput.value = "";
            return;
        }
        for (const file of files) {
            const ext = (file.name.split(".").pop() || "").toLowerCase();
            if (allowedExt.length > 0 && !allowedExt.includes(ext)) {
                mostraErroreFile("Formato non consentito (" + file.name + "). Usa PDF, JPG, JPEG o PNG.");
                fileInput.value = "";
                return;
            }
            if (maxBytes > 0 && file.size > maxBytes) {
                const mb = Math.round(maxBytes / (1024 * 1024));
                mostraErroreFile("Il file " + file.name + " supera il limite di " + mb + " MB.");
                fileInput.value = "";
                return;
            }
        }
        mostraListaFile(files);
    });
}
