// 1. Elementi HTML
const mapElement = document.getElementById("map");
const apiUrl = mapElement.dataset.apiUrl;
const searchInput = document.getElementById("search-regiments");
const resultsContainer = document.getElementById("regiments-results");
const regimentsCount = document.getElementById("regiments-count");

// 2. Creiamo la mappa
const map = L.map("map");

// 3. Limiti geografici dell'Italia
const italiaBounds = L.latLngBounds(
    [35.0, 6.0],
    [48.0, 19.0]
);

map.setMaxBounds(italiaBounds);
map.setMinZoom(5);
map.setMaxZoom(12);
map.setView([41.9028, 12.4964], 5);

// 4. Cartografia
L.tileLayer(
    "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    {
        attribution: "&copy; OpenStreetMap contributors"
    }
).addTo(map);

// 5. Stato dati e marker associati ai reggimenti
let dati = [];
let totaleMarker = 0;
const markerPerId = {};

function creaMarker(localita) {
    // Crea il marker Leaflet con popup (sede, coordinate Google Maps e link scheda)
    if (localita.latitudine == null || localita.longitudine == null) {
        return;
    }

    const marker = L.marker([localita.latitudine, localita.longitudine]).addTo(map);

    const popup = document.createElement("div");

    const titolo = document.createElement("h3");
    titolo.textContent = localita.nome;
    popup.appendChild(titolo);

    if (localita.simbolo) {
        const img = document.createElement("img");
        img.src = (localita.simbolo.startsWith("http") || localita.simbolo.startsWith("/"))
            ? localita.simbolo
            : `/static/${localita.simbolo}`;
        img.alt = `Stemma ${localita.nome}`;
        img.style.width = "100px";
        img.style.height = "100px";
        img.style.objectFit = "contain";
        popup.appendChild(img);
    }

    const sedeEl = document.createElement("p");
    sedeEl.style.margin = "6px 0 2px";
    sedeEl.textContent = `Sede: ${localita.sede || "Non specificata"}`;
    popup.appendChild(sedeEl);

    const coordEl = document.createElement("p");
    coordEl.style.margin = "0 0 8px";
    coordEl.style.fontSize = "12px";

    const mapsLink = document.createElement("a");
    mapsLink.href = `https://www.google.com/maps/dir/?api=1&destination=${localita.latitudine},${localita.longitudine}`;
    mapsLink.target = "_blank";
    mapsLink.rel = "noopener noreferrer";
    mapsLink.title = "Ottieni indicazioni";
    mapsLink.textContent = `Coordinate: ${localita.latitudine}, ${localita.longitudine} ↗`;
    coordEl.appendChild(mapsLink);
    popup.appendChild(coordEl);

    const link = document.createElement("a");
    link.href = `/reggimenti/${localita.id}`;
    link.textContent = "Visualizza reggimento";
    popup.appendChild(link);

    marker.bindPopup(popup);
    marker.bindTooltip(localita.nome, {
        permanent: false,
        direction: "top"
    });

    markerPerId[localita.id] = marker;
    totaleMarker += 1;
}

function mostraRisultati(lista) {
    // Popola la lista laterale con i reggimenti filtrati collegandoli ai rispettivi marker
    resultsContainer.innerHTML = "";

    if (lista.length === 0) {
        const empty = document.createElement("div");
        empty.className = "no-results";
        empty.textContent = "Nessun reggimento trovato.";
        resultsContainer.appendChild(empty);
        return;
    }

    lista.forEach((localita) => {
        const risultato = document.createElement("div");
        risultato.className = "regiment-result";

        const nome = document.createElement("strong");
        nome.textContent = localita.nome;

        const sede = document.createElement("span");
        sede.textContent = localita.sede || "Sede non disponibile";

        risultato.appendChild(nome);
        risultato.appendChild(sede);

        risultato.addEventListener("click", () => {
            const marker = markerPerId[localita.id];
            if (!marker) {
                return;
            }
            map.setView(marker.getLatLng(), 9);
            marker.openPopup();
        });

        resultsContainer.appendChild(risultato);
    });
}

// 7. Ricerca per nome o città
searchInput.addEventListener("input", () => {
    const ricerca = searchInput.value.trim().toLowerCase();

    const risultati = dati.filter((localita) => {
        const nome = (localita.nome || "").toLowerCase();
        const sede = (localita.sede || "").toLowerCase();
        return nome.includes(ricerca) || sede.includes(ricerca);
    });

    mostraRisultati(risultati);
});

function caricaReggimenti() {
    // Carica i reggimenti dall'API e popola mappa, sidebar e contatore
    fetch(apiUrl)
        .then((response) => {
            if (!response.ok) {
                throw new Error("Errore nella richiesta: " + response.status);
            }
            return response.json();
        })
        .then((data) => {
            dati = data;
            totaleMarker = 0;
            dati.forEach(creaMarker);
            mostraRisultati(dati);
            regimentsCount.textContent =
                "Reggimenti caricati: " + totaleMarker;

        })
        .catch((error) => {
            console.error("Errore durante il caricamento dei reggimenti:", error);
            resultsContainer.innerHTML = "";
            const errEl = document.createElement("div");
            errEl.className = "no-results";
            errEl.textContent = "Impossibile caricare i reggimenti.";
            resultsContainer.appendChild(errEl);
        });
}

caricaReggimenti();
