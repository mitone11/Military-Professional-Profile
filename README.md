# MPP – Military Professional Profile

Applicazione web Flask per la gestione, consultazione e verifica delle carriere professionali, dei reggimenti, dei gradi, delle qualifiche e delle uniformi del personale militare.

---

## Obiettivo e problema risolto

L'idea di **MPP (Military Professional Profile)** nasce da un'esigenza operativa concreta: durante il servizio, ho notato diverse volte che in Forza Armata lo strumento principale per rintracciare i colleghi era un semplice elenco telefonico, rendendo difficile reperire informazioni aggiornate sugli altri militari — soprattutto in occasione di trasferimenti o cambi di incarico. Pur tenendo conto delle necessarie esigenze di riservatezza, molte informazioni professionali e di servizio sono di fatto pubbliche, ma risultano frammentate e disordinate.

Da qui nasce l'obiettivo di realizzare una sorta di **"LinkedIn dell'Esercito"**, una piattaforma web centralizzata che organizza i profili di carriera e integra funzionalità pratiche pensate per la vita quotidiana del personale militare:
- consultare in modo rapido il fascicolo professionale dei colleghi attivi (grado, reparto, incarichi, corsi, brevetti e onorificenze) tramite ricerca e filtri mirati;
- visualizzare su mappa quanti sono i reggimenti e dove sono dislocati sul territorio nazionale;
- consultare una guida chiara sulle uniformi e sulle decorazioni/distintivi indossabili, con configuratore interattivo;
- segnalare errori o dati mancanti con allegati probatori e gestire l'intero ciclo di approvazione tramite un pannello amministrativo dedicato.

---

## Funzionalità principali

- **Autenticazione e sessione** — Login, registrazione vincolata al dominio istituzionale (`@esercito.difesa.it`), timeout automatico per inattività (15 minuti) e heartbeat client-side.
- **Dashboard e ricerca profili** — Consultazione rapida dei profili attivi con ricerca testuale e filtri multipli per reggimento, grado e corso, con paginazione lato server.
- **Carriera personale e segnalazioni** — Visualizzazione di incarichi, corsi, brevetti/qualifiche e onorificenze; invio segnalazioni per correzioni o dati mancanti con allegati (PDF/JPG/PNG, max 3 file) e verifica dei magic bytes.
- **Mappa e schede reggimenti** — Mappa interattiva geografica (Leaflet / OpenStreetMap) dei reggimenti con coordinate e pagine di dettaglio dedicate.
- **Guida alle uniformi e configuratore** — Esplorazione di gradi, qualifiche/brevetti e onorificenze e configuratore interattivo SVG dell'uniforme con esportazione JPG come foto profilo.
- **Pannello amministrativo** — Gestione iscrizioni (`pending` / `active` / `rejected`), popolamento profili e carriere, valutazione segnalazioni con motivazione, CRUD completo di cataloghi carriera e reggimenti.

---

## Architettura e motivazione delle scelte (Tech Stack)

| Livello | Tecnologia / Libreria |
|---|---|
| Web framework | Flask (`>=3.1,<4`) |
| ORM | Flask-SQLAlchemy (`>=3.1.1,<4`) / SQLAlchemy (`>=2.0,<3`) |
| Autenticazione | Flask-Login (`>=0.6.3,<1`) |
| Sicurezza e utilità | Werkzeug (`>=3.1,<4`) |
| Frontend | Jinja2, CSS, JavaScript, Leaflet, SVG |
| Database | SQLite (default) |

### Scelte progettuali e trade-off

- **Scelta dello stack iniziale (Flask, Jinja2, HTML/CSS e JavaScript):** alcune scelte architetturali derivano dal fatto che lo sviluppo del progetto è iniziato in un momento del corso in cui diversi framework o linguaggi più avanzati non erano ancora stati trattati. Si è quindi scelto di partire da tecnologie chiare e direttamente controllabili (Python/Flask + Jinja2 + JavaScript), arricchendole progressivamente con struttura modulare e API JSON.
- **Flask con Application Factory e Blueprint modulari (`auth`, `main`, `career`, `search`, `regiments`, `uniforms`, `admin`):** mantiene pieno controllo su routing, query, servizi di dominio e API JSON, separando chiaramente le responsabilità tra route HTTP, logica applicativa (`services.py`) e presentazione (`templates/`).
- **SQLAlchemy ORM + SQLite con `PRAGMA foreign_keys=ON`:** permette di modellare in modo chiaro le 14 tabelle relazionali (profili, cataloghi, associazioni di carriera, segnalazioni e allegati) senza richiedere un server DB esterno per l'esecuzione locale, restando pronto anche per PostgreSQL/MySQL modificando `DATABASE_URL`.
- **Frontend Jinja2 + JavaScript + CSS modulare:** scelta orientata alla semplicità di avvio e manutenibilità, garantendo comunque interazioni dinamiche lato client tramite chiamate `fetch` (ricerca paginata, modali segnalazione, mappa Leaflet e configuratore SVG).
- **Sicurezza upload fuori da `static/`:** gli allegati delle segnalazioni sono salvati in `instance/uploads/career/` con nomi casuali (UUID), verifica dei *magic bytes* reali del file e controllo dei permessi lato server su `/allegati/<id>` (accessibile solo al proprietario o all'amministratore, bloccando eventuali accessi a percorsi non autorizzati).

---

## Struttura del progetto

### Backend (`app/`, `scripts/`, `run.py`)

```text
app/
  __init__.py          # Application factory, filtro media_url, registrazione blueprint
  config.py            # Classe Config con loader automatico per .env
  models/              # Modelli SQLAlchemy (14 tabelle: utenti, profili, cataloghi, segnalazioni)
  auth/                # Blueprint autenticazione, registrazione e gestione sessione
  main/                # Dashboard e sotto-blueprint: career, search, regiments, uniforms
  admin/               # Blueprint e servizi del pannello amministrativo
scripts/
  seed_db.py           # Script di generazione database dimostrativo
instance/              # Cartella per database SQLite e upload privati (allegati carriera)
run.py                 # Entry point dell'applicazione
```

### Frontend (`app/templates/`, `app/static/`)

```text
app/
  templates/           # Template HTML Jinja2 (base.html, auth, main, career, search, regiments, uniforms, admin)
  static/
    css/               # Fogli di stile modulari per pagina
    js/                # Script JavaScript (ricerca, mappa Leaflet, configuratore SVG, modali, admin)
    images/            # Immagini di gradi, distintivi, reggimenti e configuratore SVG uniforme
```

### Configurazione e dipendenze

```text
.env                   # File variabili d'ambiente locale (vuoto di default)
.env.example           # Modello completo delle variabili configurabili
.gitignore             # Esclusioni per repository Git
requirements.txt       # Dipendenze Python
```

---

## Avvio locale

### Requisiti

- Python **3.11+** (consigliato 3.12 o 3.13)

### 1. Creare e attivare l'ambiente virtuale

**Windows (PowerShell):**

Creare l'ambiente virtuale (solo la prima volta):

```powershell
python -m venv .venv
```

Attivare l'ambiente virtuale:

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

Creare l'ambiente virtuale (solo la prima volta):

```bash
python3 -m venv .venv
```

Attivare l'ambiente virtuale:

```bash
source .venv/bin/activate
```

### 2. Installare le dipendenze

```powershell
pip install -r requirements.txt
```

### 3. Configurare le variabili d'ambiente (`.env`)

Alla radice del progetto è presente un file `.env` vuoto (utilizzabile così com'è per i valori predefiniti) e un file di riferimento `.env.example`.

| Variabile | Default | Descrizione |
|---|---|---|
| `SECRET_KEY` | `dev-only-secret-key-change-in-production` | Chiave di firma sessioni Flask |
| `DATABASE_URL` | `sqlite:///mpp.db` | Stringa di connessione SQLAlchemy |
| `AUTO_CREATE_DB` | `True` | Creazione automatica tabelle all'avvio factory |
| `PERMANENT_SESSION_LIFETIME_MINUTES` | `15` | Timeout inattività sessione (minuti) |
| `MAX_CONTENT_LENGTH_MB` | `50` | Limite massimo payload HTTP (MB) |
| `CAREER_MAX_FILE_SIZE_MB` | `10` | Limite singolo allegato carriera (MB) |
| `CAREER_MAX_ALLEGATI` | `3` | Numero massimo di allegati per segnalazione |
| `CAREER_REPORT_MAX_LEN` | `1000` | Lunghezza massima descrizione segnalazione |
| `AUTH_EMAIL_DOMINIO` | `@esercito.difesa.it` | Dominio email richiesto in registrazione |
| `SEARCH_PROFILI_PER_PAGINA` | `51` | Numero di profili per pagina nella ricerca |
| `ADMIN_UTENTI_PER_PAGINA` | `20` | Numero di utenti per pagina nel pannello admin |

### 4. Generare il database dimostrativo

```powershell
python scripts/seed_db.py
```

Lo script crea `instance/mpp.db` popolato con:
- **1 profilo amministratore**
- **100 utenti attivi** con profilo completo e almeno **5 voci di carriera** ciascuno
- **10 reggimenti** (`Reggimento <Città>`) con coordinate geografiche reali
- **10 gradi**, **10 incarichi**, **10 corsi**, **10 brevetti/qualifiche**, **10 onorificenze** con immagini collegate tramite link Wikipedia / Wikimedia Commons

### 5. Avviare l'applicazione

```powershell
python run.py
```

Il server si avvia su `http://127.0.0.1:5000`.

---

## Credenziali generate

| Ruolo | Email | Password |
|---|---|---|
| **Amministratore** | `admin@esercito.difesa.it` | `AdminMPP!2026` |
| **Utenti standard (100)** | `militare001@esercito.difesa.it` … `militare100@esercito.difesa.it` | `Militare!2026` |

---

## Note sul database e sulle cartelle di upload

- Il pacchetto viene consegnato senza database precompilato: eseguire `python scripts/seed_db.py` prima di avviare `python run.py`.
- Gli allegati privati delle segnalazioni vengono salvati fuori da `static/` in `instance/uploads/career/` e serviti solo al proprietario o agli amministratori.
- Le immagini caricate dal pannello admin o dal configuratore uniforme vengono salvate in `app/static/images/` (`profiles/`, `reggimenti/`, `gradi/`, `distintivi/`).

---

## Dichiarazione uso di AI

Si dichiara che per la realizzazione del presente progetto software ci si è avvalsi dell'ausilio dei seguenti strumenti di Intelligenza Artificiale Generativa:

- **Antigravity (Google DeepMind):** utilizzato come supporto per la stesura e rifinitura di moduli applicativi, generazione della documentazione (`README.md`), script di seeding dimostrativo e verifica/audit del codice.
- **OpenAI Codex:** utilizzato come supporto per attività di sviluppo, refactoring, analisi tecnica e generazione/revisione di codice.

L'architettura del software, la logica di business, la modellazione del dominio militare e le scelte progettuali rimangono interamente frutto dell'elaborazione originale dell'autore.

L'autore dichiara di aver effettuato personalmente la verifica funzionale e di sicurezza del codice generato, **assumendosi la piena e personale responsabilità del progetto presentato**.
