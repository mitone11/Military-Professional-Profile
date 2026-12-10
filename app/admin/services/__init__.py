# Pacchetto servizi admin suddiviso per ambito: iscrizioni, segnalazioni e cataloghi/reggimenti.

from .cataloghi_reggimenti import (
    aggiorna_reggimento,
    crea_reggimento,
    elimina_elemento_catalogo,
    elimina_reggimento,
    ottieni_config_catalogo,
    ottieni_elementi_catalogo,
    ottieni_riepilogo_cataloghi,
    ottieni_tutti_reggimenti,
    parse_coordinate,
    salva_elemento_catalogo,
)
from .iscrizioni import (
    _costruisci_campi_aggiunta_admin,
    aggiungi_voce_carriera_admin,
    conta_utenti_online,
    ottieni_riepilogo_dashboard_admin,
    recupera_contesto_profilo_admin,
    recupera_dashboard_iscrizioni,
    recupera_pagina_iscrizioni,
    rifiuta_iscrizione_utente,
    salva_profilo_e_gestisci_iscrizione,
)
from .segnalazioni import (
    recupera_segnalazioni_admin,
    valuta_segnalazione_admin,
)
