/* Logica della pagina personale carriera: modale segnalazione, fetch voci e controllo allegati. */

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

const maxFiles = parseInt(form?.dataset.maxFiles || "3", 10);
const allowedExt = (form?.dataset.allowedExtensions || "").split(",").filter(Boolean);
const maxBytes = parseInt(form?.dataset.maxFileSize || "0", 10);
const vociBaseUrl = form?.dataset.vociUrl || "/api/mia-carriera/voci";

function mostraErroreFile(msg) {
    if (!errorBox) return;
    errorBox.textContent = msg;
    errorBox.hidden = !msg;
}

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

function nascondiVoci() {
    if (!datoGroup || !datoSelect) return;
    datoGroup.hidden = true;
    datoSelect.required = false;
    datoSelect.innerHTML = '<option value="">Seleziona il dato...</option>';
}

function resetFormSegnalazione() {
    if (form) form.reset();
    nascondiVoci();
    mostraListaFile([]);
    mostraErroreFile("");
}

function apriForm(sezione) {
    if (!modal) return;
    resetFormSegnalazione();
    if (sezioneInput) sezioneInput.value = sezione;
    if (sezioneLabel) sezioneLabel.textContent = sezione;
    modal.style.display = "flex";
    modal.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";
}

function chiudiForm() {
    if (!modal) return;
    modal.style.display = "none";
    modal.setAttribute("aria-hidden", "true");
    document.body.style.overflow = "";
    resetFormSegnalazione();
}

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

openButtons.forEach(function (btn) {
    btn.addEventListener("click", function () {
        apriForm(btn.dataset.sezione || "");
    });
});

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

if (tipoSelect) {
    tipoSelect.addEventListener("change", function () {
        if (tipoSelect.value === "correzione") {
            caricaVociSezione(sezioneInput?.value || "");
        } else {
            nascondiVoci();
        }
    });
}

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
