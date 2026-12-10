let modalita = "login";

const DOMINIO_EMAIL = "@esercito.difesa.it";

// Riferimenti DOM
const authContainer = document.getElementById("auth-container");
const loginForm = document.getElementById("login-form");
const formTitle = document.getElementById("form-title");
const submitButton = document.getElementById("submit-button");

const emailInput = document.getElementById("email");
const emailFeedback = document.getElementById("email-feedback");

const passwordInput = document.getElementById("password");
const passwordConfirm = document.getElementById("password-confirm");
const passwordConfirmFeedback = document.getElementById("password-confirm-feedback");
const labelConfirmPassword = document.getElementById("label-confirm-password");
const togglePassword = document.getElementById("toggle-password");
const iconEyeClosed = togglePassword.querySelector(".icon-eye-closed");
const iconEyeOpen = togglePassword.querySelector(".icon-eye-open");

function impostaVisibilitaPassword(visibile) {
    passwordInput.type = visibile ? "text" : "password";
    iconEyeClosed.hidden = visibile;
    iconEyeOpen.hidden = !visibile;
}

const passwordRequirements = document.getElementById("password-requirements");
const requisiti = {
    length: document.getElementById("req-length"),
    upper: document.getElementById("req-upper"),
    lower: document.getElementById("req-lower"),
    number: document.getElementById("req-number"),
    special: document.getElementById("req-special")
};

const switchLink = document.getElementById("switch-link");
const switchText = document.getElementById("switch-text");


// ==========================================
// 1. VALIDAZIONE
// ==========================================

function valutaPassword(password) {
    const controlli = {
        length: password.length >= 8,
        upper: /[A-Z]/.test(password),
        lower: /[a-z]/.test(password),
        number: /[0-9]/.test(password),
        special: /[!?%$*#]/.test(password)
    };
    const valida = Object.values(controlli).every(Boolean);
    return { controlli, valida };
}

function controllaEmail() {
    if (modalita !== "register") return true;

    const email = emailInput.value.trim().toLowerCase();
    if (!email) {
        emailFeedback.hidden = true;
        emailFeedback.textContent = "";
        return false;
    }

    const valida = email.endsWith(DOMINIO_EMAIL);
    emailFeedback.hidden = false;
    emailFeedback.textContent = valida
        ? "Dominio email corretto!"
        : `L'email deve appartenere al dominio ${DOMINIO_EMAIL}`;
    emailFeedback.style.color = valida ? "green" : "red";
    return valida;
}

function controllaPassword() {
    if (modalita !== "register") return true;

    const password = passwordInput.value;
    const { controlli, valida } = valutaPassword(password);

    passwordRequirements.hidden = password.length === 0;

    for (const requisito in controlli) {
        requisiti[requisito].style.color = controlli[requisito] ? "green" : "red";
    }
    return valida;
}

function controllaConfermaPassword() {
    if (modalita !== "register") return true;

    if (!passwordConfirm.value) {
        passwordConfirmFeedback.hidden = true;
        return false;
    }

    const coincide = passwordInput.value !== "" && passwordInput.value === passwordConfirm.value;
    passwordConfirmFeedback.hidden = false;
    passwordConfirmFeedback.textContent = coincide
        ? "Le password coincidono!"
        : "Le due password non coincidono!";
    passwordConfirmFeedback.style.color = coincide ? "green" : "red";
    return coincide;
}


// ==========================================
// 2. CAMBIO MODALITÀ E PULIZIA
// ==========================================

function pulisciCampi() {
    emailInput.value = "";
    passwordInput.value = "";
    passwordConfirm.value = "";

    emailFeedback.textContent = "";
    emailFeedback.hidden = true;
    passwordConfirmFeedback.hidden = true;
    passwordRequirements.hidden = true;

    for (const requisito in requisiti) {
        requisiti[requisito].style.color = "black";
    }

    impostaVisibilitaPassword(false);
}

function impostaModalita(nuovaModalita) {
    modalita = nuovaModalita;
    const isReg = modalita === "register";

    formTitle.textContent = isReg ? "Crea un account:" : "Bentornato";
    submitButton.value = isReg ? "Registrati" : "Login";
    loginForm.action = isReg ? "/auth/register" : "/auth/login";

    switchText.textContent = isReg ? "Sei già registrato?" : "Non sei ancora registrato?";
    switchLink.textContent = isReg ? "Accedi qui!" : "Registrati qui!";

    labelConfirmPassword.hidden = !isReg;
    passwordConfirm.hidden = !isReg;
    passwordConfirm.required = isReg;

    emailFeedback.hidden = true;
    passwordRequirements.hidden = true;
    passwordConfirmFeedback.hidden = true;

    // In registrazione nascondiamo l'occhio, nel login lo mostriamo
    togglePassword.hidden = isReg;
}


// ==========================================
// 3. EVENT LISTENER E INIZIALIZZAZIONE
// ==========================================

impostaModalita(authContainer.dataset.modalita === "register" ? "register" : "login");

switchLink.addEventListener("click", (event) => {
    event.preventDefault();
    pulisciCampi();
    impostaModalita(modalita === "login" ? "register" : "login");
});

emailInput.addEventListener("input", () => controllaEmail());
passwordInput.addEventListener("input", () => {
    controllaPassword();
    controllaConfermaPassword();
});
passwordConfirm.addEventListener("input", () => controllaConfermaPassword());

togglePassword.addEventListener("click", () => {
    impostaVisibilitaPassword(passwordInput.type === "password");
});

loginForm.addEventListener("submit", (event) => {
    if (modalita !== "register") return;

    const emailOk = controllaEmail();
    const passwordOk = controllaPassword();
    const confermaOk = controllaConfermaPassword();

    if (!emailOk || !passwordOk || !confermaOk) {
        event.preventDefault();
    }
});

// Nasconde i consigli verdi quando si esce dal campo e li riapre al focus
emailInput.addEventListener("blur", () => {
    if (emailFeedback.style.color === "green") emailFeedback.hidden = true;
});
emailInput.addEventListener("focus", () => {
    if (emailFeedback.style.color === "green") emailFeedback.hidden = false;
});

passwordConfirm.addEventListener("blur", () => {
    if (passwordConfirmFeedback.style.color === "green") passwordConfirmFeedback.hidden = true;
});
passwordConfirm.addEventListener("focus", () => {
    if (passwordConfirmFeedback.style.color === "green" && passwordConfirm.value !== "") {
        passwordConfirmFeedback.hidden = false;
    }
});

passwordInput.addEventListener("blur", () => {
    if (valutaPassword(passwordInput.value).valida) {
        passwordRequirements.hidden = true;
    }
});
passwordInput.addEventListener("focus", () => {
    if (modalita === "register") {
        controllaPassword();
        passwordRequirements.hidden = false;
    }
});

document.querySelectorAll(".close-popup").forEach((button) => {
    button.addEventListener("click", () => {
        button.closest(".popup-overlay").remove();
    });
});
