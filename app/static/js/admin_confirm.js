/* Gestione del popup di conferma in pagina (usato dalle azioni amministrative). */

(function () {
    document.addEventListener("DOMContentLoaded", function () {
        // Riferimenti agli elementi HTML del popup di conferma condiviso
        const overlay = document.getElementById("career-confirm-popup");
        const titleEl = document.getElementById("career-confirm-title");
        const msgEl = document.getElementById("career-confirm-message");
        const cancelBtn = document.getElementById("career-confirm-cancel");
        const okBtn = document.getElementById("career-confirm-ok");

        // Memorizza la funzione da eseguire se l'utente preme "Conferma"
        let pendingCallback = null;

        // Nasconde il popup, aggiorna lo stato accessibile e azzera l'azione in attesa
        function closeConfirm() {
            if (!overlay) return;
            overlay.hidden = true;
            overlay.setAttribute("aria-hidden", "true");
            pendingCallback = null;
        }

        // Compila e apre il popup con le opzioni ricevute (titolo, messaggio, testo bottone, danger, onConfirm)
        function askConfirm(options) {
            const opts = options || {};
            // Fallback di sicurezza: se il markup del popup manca, esegue subito la callback
            if (!overlay || !titleEl || !msgEl || !okBtn) {
                if (typeof opts.onConfirm === "function") opts.onConfirm();
                return;
            }

            titleEl.textContent = opts.title || "Conferma operazione";
            msgEl.textContent = opts.message || "Confermi di voler procedere?";
            okBtn.textContent = opts.confirmText || "Conferma";
            // Evidenzia in rosso il pulsante di conferma per operazioni distruttive (es. Elimina/Rifiuta)
            okBtn.classList.toggle("career-confirm-danger-btn", Boolean(opts.danger));
            pendingCallback = typeof opts.onConfirm === "function" ? opts.onConfirm : null;

            overlay.hidden = false;
            overlay.setAttribute("aria-hidden", "false");
            // Sposta il focus su "Conferma" per permettere la conferma rapida da tastiera
            okBtn.focus();
        }

        // Chiusura tramite tasto Annulla o click sullo sfondo scuro esterno
        if (cancelBtn) cancelBtn.addEventListener("click", closeConfirm);
        if (overlay) {
            overlay.addEventListener("click", function (event) {
                if (event.target === overlay) closeConfirm();
            });
        }

        // Alla conferma: salva prima la callback, chiude e pulisce il popup, poi esegue l'azione
        if (okBtn) {
            okBtn.addEventListener("click", function () {
                const cb = pendingCallback;
                closeConfirm();
                if (cb) cb();
            });
        }

        // Consente di chiudere il popup premendo il tasto Escape
        document.addEventListener("keydown", function (event) {
            if (event.key === "Escape" && overlay && !overlay.hidden) {
                closeConfirm();
            }
        });

        // Espone l'API pubblica del popup agli altri script della pagina
        window.CareerConfirm = { ask: askConfirm, close: closeConfirm };

        // Intercetta automaticamente tutti i <form> che dichiarano data-confirm-message
        document.querySelectorAll("form[data-confirm-message]").forEach(function (form) {
            form.addEventListener("submit", function (event) {
                // Evita un loop infinito quando il form viene reinviato dopo la conferma
                if (form.dataset.confirmed === "true") {
                    form.dataset.confirmed = "";
                    return;
                }
                event.preventDefault();
                askConfirm({
                    title: form.dataset.confirmTitle || "Conferma invio",
                    message: form.dataset.confirmMessage,
                    confirmText: form.dataset.confirmButton || "Conferma",
                    // Converte la stringa HTML data-confirm-danger in booleano vero/falso
                    danger: form.dataset.confirmDanger === "true",
                    onConfirm: function () {
                        form.dataset.confirmed = "true";
                        form.submit();
                    }
                });
            });
        });
    });
})();
