// Caricato da search_profiles.html con "defer":
// quando questo codice parte, l'HTML è già stato letto per intero.

// ELEMENTI HTML
const searchPage = document.getElementById("searchPage");
const apiUrl = searchPage.dataset.apiUrl;

const form = document.getElementById("searchForm");
const nomeInput = document.getElementById("nome");
const clearSearch = document.getElementById("clearSearch");

const profilesGrid = document.getElementById("profilesGrid");
const resultsCount = document.getElementById("resultsCount");
const noResults = document.getElementById("noResults");
const searchLoading = document.getElementById("searchLoading");

const pagination = document.getElementById("pagination");
const prevButton = document.getElementById("prevPage");
const nextButton = document.getElementById("nextPage");
const pageInfo = document.getElementById("pageInfo");

const resetButton = document.getElementById("resetSearch");
const resetNoResults = document.getElementById("resetNoResults");

let tempoRicerca;

// PAGINAZIONE INIZIALE
let currentPage = Number(searchPage.dataset.currentPage);
let totalPages = Number(searchPage.dataset.totalPages);


function creaSchedaProfilo(profile) {
    // Costruisce in sicurezza una scheda profilo da inserire nella griglia
    const article = document.createElement("article");
    article.className = "profile-card";

    const main = document.createElement("div");
    main.className = "profile-card-main";

    const avatar = document.createElement("div");
    avatar.className = "profile-avatar";

    if (profile.foto_url) {
        const img = document.createElement("img");
        img.src = profile.foto_url;
        img.alt = `Foto di ${profile.nome} ${profile.cognome}`;
        img.loading = "lazy";
        avatar.appendChild(img);
    } else {
        const initials = document.createElement("span");
        initials.textContent =
            (profile.nome ? profile.nome[0] : "?") +
            (profile.cognome ? profile.cognome[0] : "?");
        avatar.appendChild(initials);
    }

    const identity = document.createElement("div");
    identity.className = "profile-identity";

    const name = document.createElement("h4");
    name.textContent = `${profile.nome} ${profile.cognome}`;

    const rank = document.createElement("p");
    rank.className = "profile-rank";
    rank.textContent = profile.grado;

    identity.appendChild(name);
    identity.appendChild(rank);
    main.appendChild(avatar);
    main.appendChild(identity);

    const regiment = document.createElement("div");
    regiment.className = "profile-regiment";

    const regimentLabel = document.createElement("span");
    regimentLabel.textContent = "Reggimento attuale";

    const regimentName = document.createElement("strong");
    regimentName.textContent = profile.reggimento;

    regiment.appendChild(regimentLabel);
    regiment.appendChild(regimentName);

    const link = document.createElement("a");
    link.href = profile.career_url;
    link.className = "profile-card-link";
    link.textContent = "Visualizza carriera →";

    article.appendChild(main);
    article.appendChild(regiment);
    article.appendChild(link);

    return article;
}


function aggiornaRisultati(data) {
    // Aggiorna la griglia risultati, il contatore e i pulsanti di paginazione
    const risultati = data.results;
    const paginazione = data.pagination;

    profilesGrid.innerHTML = "";
    risultati.forEach((profile) => {
        profilesGrid.appendChild(creaSchedaProfilo(profile));
    });

    noResults.hidden = risultati.length !== 0;
    pagination.hidden = risultati.length === 0;

    currentPage = risultati.length === 0 ? 0 : paginazione.page;
    totalPages = paginazione.pages;

    const primoRisultato = paginazione.total === 0
        ? 0
        : (currentPage - 1) * paginazione.per_page + 1;
    const ultimoRisultato = Math.min(
        currentPage * paginazione.per_page,
        paginazione.total
    );

    resultsCount.textContent =
        `${primoRisultato}–${ultimoRisultato} di ${paginazione.total} risultati`;
    pageInfo.textContent = `Pagina ${currentPage} di ${totalPages}`;

    prevButton.disabled = !paginazione.has_prev;
    nextButton.disabled = !paginazione.has_next;
}


function cercaProfili(pagina) {
    // Richiede all'API i profili filtrati per la pagina indicata
    const parametri = new URLSearchParams(new FormData(form));
    parametri.set("page", pagina);

    profilesGrid.style.display = "none";
    noResults.hidden = true;
    pagination.hidden = true;
    searchLoading.hidden = false;

    fetch(`${apiUrl}?${parametri.toString()}`)
        .then((response) => {
            if (!response.ok) {
                throw new Error("Errore nella richiesta: " + response.status);
            }
            return response.json();
        })
        .then((data) => {
            aggiornaRisultati(data);
            profilesGrid.style.display = data.results.length > 0 ? "" : "none";
        })
        .catch((error) => {
            profilesGrid.style.display = "none";
            console.error("Errore durante la ricerca:", error);
            alert("Si è verificato un errore durante il caricamento dei profili.");
        })
        .finally(() => {
            searchLoading.hidden = true;
        });
}


// INVIO DEL FORM
form.addEventListener("submit", (event) => {
    event.preventDefault();
    // Annulla l'eventuale ricerca automatica in coda per evitare doppie chiamate
    clearTimeout(tempoRicerca);
    cercaProfili(1);
});


// RICERCA AUTOMATICA PER NOME (DEBOUNCE 700ms)
nomeInput.addEventListener("input", () => {
    clearSearch.hidden = nomeInput.value.trim() === "";

    // Cancella il timer della battuta precedente e ne fa partire uno nuovo:
    // la chiamata parte solo 700ms dopo l'ultimo carattere digitato.
    clearTimeout(tempoRicerca);
    tempoRicerca = setTimeout(() => {
        cercaProfili(1);
    }, 700);
});


// CANCELLA IL CONTENUTO DELLA RICERCA
clearSearch.addEventListener("click", () => {
    nomeInput.value = "";
    clearSearch.hidden = true;
    nomeInput.focus();
    clearTimeout(tempoRicerca);
    cercaProfili(1);
});


// RICERCA AUTOMATICA QUANDO CAMBIA UNA CHECKBOX
form.addEventListener("change", (event) => {
    if (event.target.type === "checkbox") {
        cercaProfili(1);
    }
});


// PAGINA PRECEDENTE E SUCCESSIVA
prevButton.addEventListener("click", () => {
    if (currentPage > 1) {
        cercaProfili(currentPage - 1);
    }
});

nextButton.addEventListener("click", () => {
    if (currentPage < totalPages) {
        cercaProfili(currentPage + 1);
    }
});


function azzeraFiltri() {
    // Ripulisce il campo nome, deseleziona i filtri e ricarica la prima pagina
    clearTimeout(tempoRicerca);
    nomeInput.value = "";
    clearSearch.hidden = true;
    form.querySelectorAll('input[type="checkbox"]').forEach((cb) => {
        cb.checked = false;
    });
    cercaProfili(1);
}

if (resetButton) {
    resetButton.addEventListener("click", (event) => {
        event.preventDefault();
        azzeraFiltri();
    });
}

if (resetNoResults) {
    resetNoResults.addEventListener("click", azzeraFiltri);
}


// APRI / CHIUDI GRUPPI FILTRI
document.querySelectorAll(".filter-toggle").forEach((button) => {
    button.addEventListener("click", () => {
        const body = document.getElementById(button.getAttribute("aria-controls"));
        if (!body) {
            return;
        }
        const aperto = button.getAttribute("aria-expanded") === "true";
        button.setAttribute("aria-expanded", String(!aperto));
        body.hidden = aperto;
    });
});
