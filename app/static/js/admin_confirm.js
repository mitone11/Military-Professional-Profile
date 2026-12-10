/* Gestione del popup di conferma in pagina (usato da admin). */

(function () {
    document.addEventListener("DOMContentLoaded", function () {
        const overlay = document.getElementById("career-confirm-popup");
        const titleEl = document.getElementById("career-confirm-title");
        const msgEl = document.getElementById("career-confirm-message");
        const cancelBtn = document.getElementById("career-confirm-cancel");
        const okBtn = document.getElementById("career-confirm-ok");
        let pendingCallback = null;

        function closeConfirm() {
            if (!overlay) return;
            overlay.hidden = true;
            overlay.setAttribute("aria-hidden", "true");
            pendingCallback = null;
        }

        function askConfirm(options) {
            const opts = options || {};
            if (!overlay || !titleEl || !msgEl || !okBtn) {
                if (typeof opts.onConfirm === "function") opts.onConfirm();
                return;
            }

            titleEl.textContent = opts.title || "Conferma operazione";
            msgEl.textContent = opts.message || "Confermi di voler procedere?";
            okBtn.textContent = opts.confirmText || "Conferma";
            okBtn.classList.toggle("career-confirm-danger-btn", Boolean(opts.danger));
            pendingCallback = typeof opts.onConfirm === "function" ? opts.onConfirm : null;

            overlay.hidden = false;
            overlay.setAttribute("aria-hidden", "false");
            okBtn.focus();
        }

        if (cancelBtn) cancelBtn.addEventListener("click", closeConfirm);
        if (overlay) {
            overlay.addEventListener("click", function (event) {
                if (event.target === overlay) closeConfirm();
            });
        }
        if (okBtn) {
            okBtn.addEventListener("click", function () {
                const cb = pendingCallback;
                closeConfirm();
                if (cb) cb();
            });
        }

        document.addEventListener("keydown", function (event) {
            if (event.key === "Escape" && overlay && !overlay.hidden) {
                closeConfirm();
            }
        });

        window.CareerConfirm = { ask: askConfirm, close: closeConfirm };

        document.querySelectorAll("form[data-confirm-message]").forEach(function (form) {
            form.addEventListener("submit", function (event) {
                if (form.dataset.confirmed === "true") {
                    form.dataset.confirmed = "";
                    return;
                }
                event.preventDefault();
                askConfirm({
                    title: form.dataset.confirmTitle || "Conferma invio",
                    message: form.dataset.confirmMessage,
                    confirmText: form.dataset.confirmButton || "Conferma",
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
