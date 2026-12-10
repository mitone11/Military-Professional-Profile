// Caricato da base.html solo per gli utenti autenticati (con "defer":
// quando questo codice parte, l'HTML è già stato letto per intero).

const TEMPO_INATTIVITA = 15 * 60 * 1000; // 15 minuti, come nel server
const INTERVALLO_SERVER = 30 * 1000;     // al massimo un ping ogni 30 secondi
const URL_LOGIN = "/auth/login";

let timerInattivita;
let ultimoAggiornamentoServer = 0;
let richiestaInCorso = false;


// ==========================================
// 1. CONTROLLO INATTIVITÀ
// ==========================================

function vaiAlLogin() {
    // Reindirizza l'utente alla pagina di login
    window.location.href = URL_LOGIN;
}

function reimpostaTimer() {
    // Riparte il conto alla rovescia di 15 minuti
    clearTimeout(timerInattivita);
    timerInattivita = setTimeout(vaiAlLogin, TEMPO_INATTIVITA);
}

function aggiornaAttivitaServer() {
    // Avvisa il server che l'utente è ancora attivo (serve anche a "Utenti online")
    const oraAttuale = Date.now();

    if (richiestaInCorso || oraAttuale - ultimoAggiornamentoServer < INTERVALLO_SERVER) {
        return;
    }
    richiestaInCorso = true;

    fetch("/auth/attivita", { method: "POST" })
        .then((response) => {
            if (response.status === 401) {
                vaiAlLogin();
                return null;
            }
            if (!response.ok) {
                throw new Error("Errore nella richiesta: " + response.status);
            }
            return response.json();
        })
        .then((data) => {
            if (data !== null) {
                ultimoAggiornamentoServer = oraAttuale;
            }
        })
        .catch((error) => {
            console.error("Errore nel controllo della sessione:", error);
        })
        .finally(() => {
            richiestaInCorso = false;
        });
}

function rilevaAttivita() {
    // Rinnova il timer locale e aggiorna la presenza sul server
    reimpostaTimer();
    aggiornaAttivitaServer();
}

["click", "keydown", "scroll", "mousemove", "touchstart", "pointerdown"].forEach((evento) => {
    document.addEventListener(evento, rilevaAttivita, { passive: true });
});

reimpostaTimer();


// ==========================================
// 2. POPUP DI CONFERMA LOGOUT
// ==========================================

const logoutButton = document.getElementById("logout-button");
const logoutPopup = document.getElementById("logout-popup");

// Alcune pagine (es. la carriera) non hanno l'header con il pulsante "Esci"
if (logoutButton && logoutPopup) {
    logoutButton.addEventListener("click", (event) => {
        event.preventDefault();
        logoutPopup.hidden = false;
    });

    document.getElementById("cancel-logout").addEventListener("click", () => {
        logoutPopup.hidden = true;
    });

    document.getElementById("confirm-logout").addEventListener("click", () => {
        window.location.href = logoutButton.href;
    });

    // Click sullo sfondo scuro fuori dal box: chiude il popup
    logoutPopup.addEventListener("click", (event) => {
        if (event.target === logoutPopup) {
            logoutPopup.hidden = true;
        }
    });
}
