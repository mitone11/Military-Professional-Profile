/* Ricerca, cambio tab e paginazione via fetch per admin/iscrizioni nello stile di search_profiles.js. */

const pageRoot = document.getElementById("iscrizioni-page");
const apiUrl = pageRoot?.dataset.apiUrl;
const searchForm = document.getElementById("iscrizioni-search-form");
const searchInput = document.getElementById("iscrizioni-search");
const loadingEl = document.getElementById("iscrizioni-loading");
const tbody = document.getElementById("iscrizioni-tbody");
const titoloEl = document.getElementById("iscrizioni-titolo");
const countEl = document.getElementById("iscrizioni-count");
const paginationEl = document.getElementById("iscrizioni-pagination");
const prevBtn = document.getElementById("iscrizioni-prev");
const nextBtn = document.getElementById("iscrizioni-next");
const pageInfoEl = document.getElementById("iscrizioni-page-info");
const tabButtons = document.querySelectorAll(".admin-tab[data-stato]");

const TITOLI_STATO = {
    pending: "Utenti in attesa di approvazione",
    active: "Utenti attivi",
    rejected: "Richieste rifiutate",
    all: "Tutti gli utenti registrati",
};

let currentStato = pageRoot?.dataset.stato || "pending";
let currentPage = Number(pageRoot?.dataset.currentPage || 1);
let totalPages = Number(pageRoot?.dataset.totalPages || 1);
let tempoRicerca;

function creaRigaUtente(voce) {
    const tr = document.createElement("tr");

    const tdEmail = document.createElement("td");
    tdEmail.textContent = voce.email;

    const tdProfilo = document.createElement("td");
    if (voce.nome_completo) {
        tdProfilo.appendChild(document.createTextNode(voce.nome_completo));
        if (voce.grado) {
            tdProfilo.appendChild(document.createElement("br"));
            const small = document.createElement("small");
            small.textContent = voce.grado;
            tdProfilo.appendChild(small);
        }
    } else {
        const span = document.createElement("span");
        span.className = "admin-action-placeholder";
        span.textContent = "Profilo da popolare";
        tdProfilo.appendChild(span);
    }

    const tdData = document.createElement("td");
    tdData.textContent = voce.created_at_str;

    const tdStato = document.createElement("td");
    const badge = document.createElement("span");
    if (voce.account_status === "pending") {
        badge.className = "sla-badge sla-badge-urgent";
        badge.textContent = "In attesa";
    } else if (voce.account_status === "active") {
        badge.className = "status-active";
        badge.textContent = "Attivo";
    } else {
        badge.className = "status-inactive";
        badge.textContent = "Rifiutato";
    }
    tdStato.appendChild(badge);

    const tdAzioni = document.createElement("td");
    const actionsDiv = document.createElement("div");
    actionsDiv.className = "admin-inline-actions";

    const manageLink = document.createElement("a");
    manageLink.href = voce.manage_url;
    manageLink.className = "admin-btn-primary";
    manageLink.textContent = voce.account_status === "pending" ? "Popola profilo e approva" : "Modifica profilo";
    actionsDiv.appendChild(manageLink);

    if (voce.account_status === "pending" || voce.account_status === "active") {
        const isPending = voce.account_status === "pending";
        const label = isPending ? "Rifiuta" : "Elimina account";
        const form = document.createElement("form");
        form.method = "POST";
        form.action = voce.reject_url;

        const btnReject = document.createElement("button");
        btnReject.type = "submit";
        btnReject.className = "admin-btn-reject";
        btnReject.textContent = label;
        form.appendChild(btnReject);

        form.addEventListener("submit", (event) => {
            if (!window.CareerConfirm) return;
            event.preventDefault();
            window.CareerConfirm.ask({
                title: isPending ? "Rifiuta iscrizione" : "Elimina account",
                message: isPending
                    ? `Confermi di voler rifiutare la richiesta di iscrizione di ${voce.email}?`
                    : `Confermi di voler eliminare l'account di ${voce.email}?`,
                confirmText: label,
                danger: true,
                onConfirm: () => form.submit(),
            });
        });

        actionsDiv.appendChild(form);
    }

    tdAzioni.appendChild(actionsDiv);
    tr.appendChild(tdEmail);
    tr.appendChild(tdProfilo);
    tr.appendChild(tdData);
    tr.appendChild(tdStato);
    tr.appendChild(tdAzioni);
    return tr;
}

function aggiornaRisultati(data) {
    const risultati = data.results || [];
    const paginazione = data.pagination;
    currentStato = data.stato;
    currentPage = risultati.length === 0 ? 0 : paginazione.page;
    totalPages = paginazione.pages;

    tabButtons.forEach((btn) => {
        btn.classList.toggle("admin-tab-active", btn.dataset.stato === currentStato);
    });
    if (titoloEl) titoloEl.textContent = TITOLI_STATO[currentStato] || TITOLI_STATO.pending;

    const primo = paginazione.total === 0 ? 0 : (currentPage - 1) * paginazione.per_page + 1;
    const ultimo = Math.min(currentPage * paginazione.per_page, paginazione.total);
    if (countEl) countEl.textContent = `${primo}–${ultimo} di ${paginazione.total} risultati`;

    tbody.innerHTML = "";
    if (risultati.length === 0) {
        const tr = document.createElement("tr");
        const td = document.createElement("td");
        td.colSpan = 5;
        td.className = "admin-empty-cell";
        td.textContent = "Nessun utente trovato in questa categoria.";
        tr.appendChild(td);
        tbody.appendChild(tr);
    } else {
        risultati.forEach((voce) => tbody.appendChild(creaRigaUtente(voce)));
    }

    if (paginationEl) {
        paginationEl.hidden = risultati.length === 0 || totalPages <= 1;
        if (prevBtn) prevBtn.disabled = !paginazione.has_prev;
        if (nextBtn) nextBtn.disabled = !paginazione.has_next;
        if (pageInfoEl) pageInfoEl.textContent = `Pagina ${currentPage} di ${totalPages}`;
    }
}

function cercaIscrizioni(stato, pagina) {
    if (!apiUrl) return;
    const parametri = new URLSearchParams({
        stato: stato,
        q: searchInput ? searchInput.value.trim() : "",
        page: pagina,
    });

    if (loadingEl) loadingEl.hidden = false;

    fetch(`${apiUrl}?${parametri.toString()}`)
        .then((response) => {
            if (!response.ok) {
                throw new Error("Errore nella richiesta: " + response.status);
            }
            return response.json();
        })
        .then((data) => {
            aggiornaRisultati(data);
        })
        .catch((error) => {
            console.error("Errore durante la ricerca:", error);
            alert("Si è verificato un errore durante il caricamento degli utenti.");
        })
        .finally(() => {
            if (loadingEl) loadingEl.hidden = true;
        });
}

tabButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
        clearTimeout(tempoRicerca);
        cercaIscrizioni(btn.dataset.stato, 1);
    });
});

if (searchForm) {
    searchForm.addEventListener("submit", (event) => {
        event.preventDefault();
        clearTimeout(tempoRicerca);
        cercaIscrizioni(currentStato, 1);
    });
}

if (searchInput) {
    searchInput.addEventListener("input", () => {
        clearTimeout(tempoRicerca);
        tempoRicerca = setTimeout(() => {
            cercaIscrizioni(currentStato, 1);
        }, 400);
    });
}

if (prevBtn) {
    prevBtn.addEventListener("click", () => {
        if (currentPage > 1) {
            cercaIscrizioni(currentStato, currentPage - 1);
        }
    });
}

if (nextBtn) {
    nextBtn.addEventListener("click", () => {
        if (currentPage < totalPages) {
            cercaIscrizioni(currentStato, currentPage + 1);
        }
    });
}
