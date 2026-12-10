// Recupera tutti i pulsanti che aprono o chiudono una sezione.
const buttons = document.querySelectorAll(".career-section-button");

buttons.forEach((button) => {
    // Al clic, alterna l'apertura della sezione collegata a questo pulsante.
    button.addEventListener("click", () => {
        const sectionId = button.dataset.section;
        const section = document.getElementById(`section-${sectionId}`);

        // Se nel markup manca il pannello corrispondente, non prosegue.
        if (!section) return;

        // Memorizza lo stato attuale: serve a sapere se riaprire o lasciare chiuso.
        const wasOpen = section.style.display === "block";

        // Chiude tutti i pannelli e riporta le frecce e gli attributi allo stato chiuso.
        buttons.forEach((otherButton) => {
            const otherSection = document.getElementById(
                `section-${otherButton.dataset.section}`
            );

            if (otherSection) {
                otherSection.style.display = "none";
            }

            const arrow = otherButton.querySelector(".career-arrow");
            if (arrow) {
                arrow.style.transform = "rotate(0deg)";
            }

            // Comunica ai lettori di schermo che il pannello è chiuso.
            otherButton.setAttribute("aria-expanded", "false");
        });

        // Se la sezione era chiusa, la apre e aggiorna la freccia e lo stato accessibile.
        if (!wasOpen) {
            section.style.display = "block";

            const arrow = button.querySelector(".career-arrow");
            if (arrow) {
                arrow.style.transform = "rotate(180deg)";
            }

            // Comunica ai lettori di schermo che il pannello è aperto.
            button.setAttribute("aria-expanded", "true");
        }
    });
});
