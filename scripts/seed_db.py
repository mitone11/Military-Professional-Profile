"""Script di generazione e popolamento del database dimostrativo MPP.

Crea:
- 1 profilo amministratore (credenziali stampate a video e indicate nel README)
- 100 utenti standard attivi con profilo completo e almeno 5 voci di carriera ciascuno
- 10 reggimenti ("Reggimento <Città>") con coordinate reali
- 10 gradi, 10 incarichi, 10 corsi, 10 brevetti/qualifiche, 10 onorificenze
  con immagini collegate direttamente tramite link a Wikipedia / Wikimedia Commons.
"""

from datetime import date, datetime, timezone
from pathlib import Path
import random
import sys

from werkzeug.security import generate_password_hash

# Aggiunge la radice del progetto al PYTHONPATH
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import create_app
from app.models.models import (
    Assignment,
    Course,
    Honor,
    Profile,
    ProfileAssignment,
    ProfileCourse,
    ProfileHonor,
    ProfileQualification,
    Qualification,
    Rank,
    Regiment,
    User,
    db,
)

ADMIN_EMAIL = "admin@esercito.difesa.it"
ADMIN_PASSWORD = "AdminMPP!2026"
USER_PASSWORD = "Militare!2026"

REGGIMENTI_SEED = [
    ("Reggimento Roma", "Roma", 41.9028, 12.4964),
    ("Reggimento Milano", "Milano", 45.4642, 9.1900),
    ("Reggimento Torino", "Torino", 45.0703, 7.6869),
    ("Reggimento Napoli", "Napoli", 40.8518, 14.2681),
    ("Reggimento Bologna", "Bologna", 44.4949, 11.3426),
    ("Reggimento Firenze", "Firenze", 43.7696, 11.2558),
    ("Reggimento Verona", "Verona", 45.4384, 10.9916),
    ("Reggimento Palermo", "Palermo", 38.1157, 13.3615),
    ("Reggimento Bari", "Bari", 41.1171, 16.8719),
    ("Reggimento Cagliari", "Cagliari", 39.2238, 9.1217),
]

GRADI_SEED = [
    ("Soldato", "Graduati", 1, "https://upload.wikimedia.org/wikipedia/commons/4/44/Rank_insignia_of_soldato_of_the_Army_of_Italy_%281973%29.svg"),
    ("Maresciallo", "Sottufficiali", 2, "https://upload.wikimedia.org/wikipedia/commons/6/69/Rank_insignia_of_maresciallo_of_the_Army_of_Italy_%281973%29.svg"),
    ("Maresciallo Ordinario", "Sottufficiali", 3, "https://upload.wikimedia.org/wikipedia/commons/7/70/Rank_insignia_of_maresciallo_ordinario_of_the_Army_of_Italy_%281973%29.svg"),
    ("Maresciallo Capo", "Sottufficiali", 4, "https://upload.wikimedia.org/wikipedia/commons/4/4a/Rank_insignia_of_maresciallo_capo_of_the_Army_of_Italy_%281973%29.svg"),
    ("Primo Maresciallo", "Sottufficiali", 5, "https://upload.wikimedia.org/wikipedia/commons/e/ec/Rank_insignia_of_primo_maresciallo_of_the_Army_of_Italy_%281973%29.svg"),
    ("Aspirante", "Ufficiali", 6, "https://upload.wikimedia.org/wikipedia/commons/6/6e/Rank_insignia_of_Aspirante_Corpo_Sanitario_dell%E2%80%99Esercito_of_the_Army_of_Italy_%281973%29.png"),
    ("Sottotenente", "Ufficiali", 7, "https://upload.wikimedia.org/wikipedia/commons/7/72/Rank_insignia_of_sottotenete_of_the_Army_of_Italy_%281973%29.svg"),
    ("Primo Tenente", "Ufficiali", 8, "https://upload.wikimedia.org/wikipedia/commons/7/7d/Rank_insignia_of_primo_tenente_of_the_Army_of_Italy_%281973%29.png"),
    ("Capitano", "Ufficiali", 9, "https://upload.wikimedia.org/wikipedia/commons/e/e8/Rank_insignia_of_capitano_con_funzioni_di_grado_superiore_of_the_Army_of_Italy_%281973%29.png"),
    ("Generale", "Ufficiali", 10, "https://upload.wikimedia.org/wikipedia/commons/8/87/Rank_insignia_of_generale_of_the_Army_of_Italy_%281973%29.svg"),
]

INCARICHI_SEED = [
    "Comandante di Plotone",
    "Comandante di Compagnia",
    "Ufficiale Addetto alle Operazioni",
    "Ufficiale Logistico",
    "Capo Sezione Personale",
    "Istruttore Tattico",
    "Addetto alle Trasmissioni",
    "Comandante di Squadra",
    "Responsabile Sicurezza",
    "Ufficiale di Collegamento",
]

CORSI_SEED = [
    ("Corso di Stato Maggiore", "Scuola di Applicazione"),
    ("Corso di Topografia Militare", "Istituto Geografico Militare"),
    ("Corso di Difesa CBRN", "Scuola Interforze NBC"),
    ("Corso di Comunicazioni Tattiche", "Scuola delle Trasmissioni"),
    ("Corso di Logistica Operativa", "Scuola Trasporti e Materiali"),
    ("Corso di Diritto Internazionale Umanitario", "Centro Alti Studi Difesa"),
    ("Corso di Sicurezza Informatica", "Comando C4"),
    ("Corso di Primo Soccorso Tattico", "Scuola di Sanità Militare"),
    ("Corso di Lingua Inglese STANAG", "Scuola Lingue Estere"),
    ("Corso di Gestione Emergenze", "Comando Forze Operative Terrestri"),
]

BREVETTI_SEED = [
    ("Paracadutista Militare", "Brevetto", "https://upload.wikimedia.org/wikipedia/commons/4/49/Brevetto_per_paracadutista_militare_%281963-oggi%29.jpg"),
    ("Alpino in Servizio Permanente", "Qualifica", "https://upload.wikimedia.org/wikipedia/commons/d/df/Fregio_alpini_%28per_personale_in_servizio_permanente%29.png"),
    ("Corso Alta Specializzazione", "Qualifica", "https://upload.wikimedia.org/wikipedia/commons/2/29/DistintivoCASM.PNG"),
    ("Abilitazione Stato Maggiore", "Abilitazione", "https://upload.wikimedia.org/wikipedia/commons/7/77/DistintivoCorso_di_Stato_Maggiore.png"),
    ("Qualifica Comandi Militari", "Qualifica", "https://upload.wikimedia.org/wikipedia/commons/9/9d/Distintivo_comandi_militari_Esercito_italiano.png"),
    ("Distintivo d'Onore Servizio", "Abilitazione", "https://upload.wikimedia.org/wikipedia/commons/5/53/Distintivo_d%27onore_ferito_in_servizio_2008.jpg"),
    ("Operatore COMFOTER", "Qualifica", "https://upload.wikimedia.org/wikipedia/commons/6/66/Distintivo_del_Comando_Forze_Operative_Terrestri.png"),
    ("Specialista Forze Terrestri", "Qualifica", "https://upload.wikimedia.org/wikipedia/commons/6/6b/Distintivo_del_Comando_Forze_Operative_Terrestri_%282016%29.png"),
    ("Comando Militare Sardegna", "Abilitazione", "https://upload.wikimedia.org/wikipedia/commons/8/82/Distintivo_del_Comando_Militare_Esercito_%22Sardegna%22.png"),
    ("Regione Militare Nord", "Qualifica", "https://upload.wikimedia.org/wikipedia/commons/8/8b/Distintivo_del_Comando_Regione_Militare_Nord.png"),
]

ONORIFICENZE_SEED = [
    ("Croce per Anzianità di Servizio", "Anzianità", "Ministero della Difesa", "https://upload.wikimedia.org/wikipedia/commons/0/0e/Croce_Anzianit%C3%A0_servizio.JPG"),
    ("Anzianità di Servizio 16 Anni", "Anzianità", "Ministero della Difesa", "https://upload.wikimedia.org/wikipedia/commons/8/87/Anzianit%C3%A0_di_servizio_16_BAR.svg"),
    ("Anzianità di Servizio 25 Anni", "Anzianità", "Ministero della Difesa", "https://upload.wikimedia.org/wikipedia/commons/2/2f/Anzianit%C3%A0_di_servizio_25_BAR.svg"),
    ("Anzianità di Servizio 40 Anni", "Anzianità", "Ministero della Difesa", "https://upload.wikimedia.org/wikipedia/commons/5/5d/Anzianit%C3%A0_di_servizio_40_BAR.svg"),
    ("Anzianità Servizio T25", "Anzianità", "Ministero della Difesa", "https://upload.wikimedia.org/wikipedia/commons/5/56/Anzianit%C3%A0_di_servizio_T25_BAR.svg"),
    ("Merito Servizio 16 Anni", "Merito", "Stato Maggiore", "https://upload.wikimedia.org/wikipedia/commons/e/e5/Anzianit%C3%A0CFS16.png"),
    ("Distinzione Servizio 16", "Merito", "Stato Maggiore", "https://upload.wikimedia.org/wikipedia/commons/7/72/Anzianit%C3%A0GDF16.png"),
    ("Distinzione Servizio 25", "Merito", "Stato Maggiore", "https://upload.wikimedia.org/wikipedia/commons/a/a5/Anzianit%C3%A0GDF25.png"),
    ("Distinzione Servizio 40", "Merito", "Stato Maggiore", "https://upload.wikimedia.org/wikipedia/commons/a/af/Anzianit%C3%A0GDF40.png"),
    ("Medaglia di Servizio PS", "Operazioni", "Ministero della Difesa", "https://upload.wikimedia.org/wikipedia/commons/d/db/Anzianit%C3%A0PS.jpg"),
]

NOMI = [
    "Marco", "Luca", "Alessandro", "Matteo", "Andrea",
    "Francesco", "Lorenzo", "Gabriele", "Davide", "Simone",
    "Giulia", "Chiara", "Sara", "Elena", "Martina",
    "Federica", "Valentina", "Alessia", "Laura", "Beatrice",
]

COGNOMI = [
    "Rossi", "Russo", "Ferrari", "Esposito", "Bianchi",
    "Romano", "Colombo", "Ricci", "Marino", "Greco",
    "Bruno", "Gallo", "Conti", "De Luca", "Mancini",
    "Costa", "Giordano", "Rizzo", "Lombardi", "Moretti",
]


def _lista_fallback(static_root, subdir):
    cartella = static_root / "images" / subdir
    if not cartella.is_dir():
        return []
    return [f"images/{subdir}/{p.name}" for p in sorted(cartella.iterdir()) if p.is_file()]


def seed_database():
    app = create_app({"AUTO_CREATE_DB": True})
    with app.app_context():
        db.drop_all()
        db.create_all()

        static_root = Path(app.static_folder)
        fallback_reggimenti = _lista_fallback(static_root, "regiment")

        # 1. Reggimenti (10)
        reggimenti = []
        for idx, (nome, sede, lat, lon) in enumerate(REGGIMENTI_SEED):
            simbolo = fallback_reggimenti[idx % len(fallback_reggimenti)] if fallback_reggimenti else None
            reg = Regiment(
                nome=nome,
                sede=sede,
                descrizione=f"{nome}, unità operativa con sede a {sede}.",
                storia=f"Reparto storico di stanza nella città di {sede}.",
                simbolo=simbolo,
                latitudine=lat,
                longitudine=lon,
            )
            db.session.add(reg)
            reggimenti.append(reg)

        # 2. Gradi (10, collegati tramite link Wikipedia)
        gradi = [
            Rank(nome=nome, categoria=categoria, ordine=ordine, immagine=wiki_url)
            for nome, categoria, ordine, wiki_url in GRADI_SEED
        ]
        db.session.add_all(gradi)

        # 3. Incarichi (10)
        incarichi = [Assignment(nome=nome) for nome in INCARICHI_SEED]
        db.session.add_all(incarichi)

        # 4. Corsi (10)
        corsi = [
            Course(nome=nome, ente=ente, descrizione=f"{nome} organizzato da {ente}.")
            for nome, ente in CORSI_SEED
        ]
        db.session.add_all(corsi)

        # 5. Brevetti e qualifiche (10, collegati tramite link Wikipedia)
        brevetti = [
            Qualification(
                nome=nome,
                tipologia=tipologia,
                descrizione=f"{tipologia}: {nome}.",
                immagine=wiki_url,
            )
            for nome, tipologia, wiki_url in BREVETTI_SEED
        ]
        db.session.add_all(brevetti)

        # 6. Onorificenze (10, collegati tramite link Wikipedia)
        onorificenze = [
            Honor(
                nome=nome,
                categoria=categoria,
                ente=ente,
                descrizione=f"{nome} conferita da {ente}.",
                immagine=wiki_url,
            )
            for nome, categoria, ente, wiki_url in ONORIFICENZE_SEED
        ]
        db.session.add_all(onorificenze)
        db.session.flush()

        # 7. Profilo Admin
        now_utc = datetime.now(timezone.utc)
        admin_user = User(
            email=ADMIN_EMAIL,
            password_hash=generate_password_hash(ADMIN_PASSWORD),
            role="admin",
            account_status="active",
            email_verified_at=now_utc,
        )
        db.session.add(admin_user)
        db.session.flush()
        db.session.add(
            Profile(
                user_id=admin_user.id,
                nome="Amministratore",
                cognome="Sistema",
                data_nascita=date(1985, 1, 15),
                rank_id=gradi[-1].id,
                regiment_id=reggimenti[0].id,
            )
        )

        # 8. 100 Utenti con almeno 5 dati di carriera ciascuno (2 incarichi + 1 corso + 1 brevetto + 1 onorificenza = 5)
        rng = random.Random(42)
        user_hash = generate_password_hash(USER_PASSWORD)

        for i in range(1, 101):
            utente = User(
                email=f"militare{i:03d}@esercito.difesa.it",
                password_hash=user_hash,
                role="user",
                account_status="active",
                email_verified_at=now_utc,
            )
            db.session.add(utente)
            db.session.flush()

            profilo = Profile(
                user_id=utente.id,
                nome=NOMI[(i - 1) % len(NOMI)],
                cognome=COGNOMI[((i - 1) // len(NOMI)) % len(COGNOMI)],
                data_nascita=date(1980 + (i % 20), (i % 12) + 1, (i % 28) + 1),
                rank_id=gradi[(i - 1) % len(gradi)].id,
                regiment_id=reggimenti[(i - 1) % len(reggimenti)].id,
            )
            db.session.add(profilo)
            db.session.flush()

            # 2 Incarichi
            a1, a2 = rng.sample(incarichi, 2)
            r1, r2 = rng.sample(reggimenti, 2)
            db.session.add(
                ProfileAssignment(
                    profile_id=profilo.id,
                    assignment_id=a1.id,
                    regiment_id=r1.id,
                    data_inizio=date(2019, 1, 1),
                    data_fine=date(2022, 6, 30),
                )
            )
            db.session.add(
                ProfileAssignment(
                    profile_id=profilo.id,
                    assignment_id=a2.id,
                    regiment_id=r2.id,
                    data_inizio=date(2022, 7, 1),
                    data_fine=None,
                )
            )

            # 1 Corso (o 2 per alcuni profili)
            c1 = corsi[(i - 1) % len(corsi)]
            db.session.add(
                ProfileCourse(
                    profile_id=profilo.id,
                    course_id=c1.id,
                    data_inizio=date(2020, 3, 1),
                    data_fine=date(2020, 9, 1),
                )
            )

            # 1 Brevetto / Qualifica
            q1 = brevetti[(i - 1) % len(brevetti)]
            db.session.add(
                ProfileQualification(
                    profile_id=profilo.id,
                    qualification_id=q1.id,
                    data_conseguimento=date(2021, 5, 15),
                    ente_rilasciante="Centro Addestramento Esercito",
                )
            )

            # 1 Onorificenza
            h1 = onorificenze[(i - 1) % len(onorificenze)]
            db.session.add(
                ProfileHonor(
                    profile_id=profilo.id,
                    honor_id=h1.id,
                    data_conferimento=date(2023, 11, 4),
                    motivazione="Lodevole servizio prestato.",
                )
            )

        db.session.commit()

        print("=== DATABASE MPP GENERATO CON SUCCESSO ===")
        print(f"DB URI: {app.config['SQLALCHEMY_DATABASE_URI']}")
        print(f"Admin -> Email: {ADMIN_EMAIL} | Password: {ADMIN_PASSWORD}")
        print(f"Utenti (100) -> militare001@esercito.difesa.it .. militare100@esercito.difesa.it | Password: {USER_PASSWORD}")
        print(
            f"Cataloghi -> Reggimenti: {Regiment.query.count()}, Gradi: {Rank.query.count()}, "
            f"Incarichi: {Assignment.query.count()}, Corsi: {Course.query.count()}, "
            f"Brevetti: {Qualification.query.count()}, Onorificenze: {Honor.query.count()}"
        )


if __name__ == "__main__":
    seed_database()
