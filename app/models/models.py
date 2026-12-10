# file che gestisci e qualora necessario crea le tabelle nel database
#SQLAlchemy è un ORM (Object Relational Mapper): permette di interagire con il database
# attraverso oggetti Python anziché scrivere continuamente query SQL.
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone
#È una classe fornita da Flask-Login che aggiunge a User le proprietà e
# i metodi necessari per gestire un utente autenticato, dopo la richiameremo quando usata
from flask_login import UserMixin

#istanza usata anche da __init__
db = SQLAlchemy()

# ==========================================
# ACCOUNT UTENTI
# ==========================================

# classe user che eredita le funzionalità flask-login e rappresenta un modello del db
class User(UserMixin, db.Model):
    # nome della tabella
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), nullable=False, unique=True)
    # contiene l'hash della password e non la password stessa
    password_hash = db.Column(db.String(256), nullable=False)
    # avremo tutti user gli utenti della piattaformi e admin gli utenti gestori
    role = db.Column(db.String(20), nullable=False, default="user")
    account_status = db.Column(db.String(20), nullable=False, default="pending")
    email_verified_at = db.Column(db.DateTime(timezone=True), nullable=True)
    # lambda crea una funzione che verrà eseguita quando SQLAlchemy deve assegnare il valore predefinito.
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )
    last_seen_at = db.Column(db.DateTime(timezone=True), nullable=True, index=True)


# ==========================================
# CATALOGO GRADI
# ==========================================

class Rank(db.Model):
    __tablename__ = "ranks"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(80), nullable=False)
    categoria = db.Column(db.String(80), nullable=False)
    descrizione = db.Column(db.Text, nullable=True)
    ordine = db.Column(db.Integer, nullable=False)
    immagine = db.Column(db.String(255), nullable=True)

# ==========================================
# CATALOGO REGGIMENTI
# ==========================================

class Regiment(db.Model):
    __tablename__ = "regiments"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    descrizione = db.Column(db.Text, nullable=True)
    storia = db.Column(db.Text, nullable=True)
    sede = db.Column(db.String(120), nullable=True)

    latitudine = db.Column(db.Float, nullable=True)
    longitudine = db.Column(db.Float, nullable=True)

    simbolo = db.Column(db.String(255), nullable=True)


# ==========================================
# CATALOGO INCARICHI
# ==========================================

class Assignment(db.Model):
    __tablename__ = "assignments"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)



# ==========================================
# CATALOGO CORSI
# ==========================================

class Course(db.Model):
    __tablename__ = "courses"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    descrizione = db.Column(db.Text, nullable=True)
    ente = db.Column(db.String(120), nullable=True)
    immagine = db.Column(db.String(255), nullable=True)


# ==========================================
# CATALOGO QUALIFICHE E BREVETTI
# ==========================================

class Qualification(db.Model):
    __tablename__ = "qualifications"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    descrizione = db.Column(db.Text, nullable=True)
    tipologia = db.Column(db.String(80), nullable=False)
    immagine = db.Column(db.String(255), nullable=True)



# ==========================================
# CATALOGO ONORIFICENZE
# ==========================================

class Honor(db.Model):
    __tablename__ = "honors"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    descrizione = db.Column(db.Text, nullable=True)
    ente = db.Column(db.String(120), nullable=True)
    categoria = db.Column(db.String(80), nullable=True)
    immagine = db.Column(db.String(255), nullable=True)


# ==========================================
# PROFILO MILITARE
# ==========================================

class Profile(db.Model):
    __tablename__ = "profiles"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        unique=True
    )

    nome = db.Column(db.String(80), nullable=True)
    cognome = db.Column(db.String(80), nullable=True)
    data_nascita = db.Column(db.Date, nullable=True)
    foto = db.Column(db.String(255), nullable=True)

    rank_id = db.Column(
        db.Integer,
        db.ForeignKey("ranks.id"),
        nullable=True
    )

    regiment_id = db.Column(
        db.Integer,
        db.ForeignKey("regiments.id"),
        nullable=True
    )

    #db.relationship() non crea una colonna nel database.
    #Crea un collegamento utilizzabile in Python tra due modelli.
    #La foreign key è già stata definita con user_id.
    #La relationship ci permette di scrivere profile.user
    # e con backref=db.backref("profile", uselist=False) possiamo fare il contrario user.profile
    user = db.relationship(
        "User",
        backref=db.backref("profile", uselist=False)
    )

    #profile.rank
    rank = db.relationship("Rank", backref="profiles")
    #profile.regiment
    regiment = db.relationship("Regiment", backref="profiles")

# ==========================================
# STORICO INCARICHI
# ==========================================

# collega un profilo a un incarico presso un reggimento e relativo periodo
class ProfileAssignment(db.Model):
    __tablename__ = "profile_assignments"

    id = db.Column(db.Integer, primary_key=True)

    profile_id = db.Column(
        db.Integer,
        db.ForeignKey("profiles.id"),
        nullable=False,
        index=True
    )

    assignment_id = db.Column(
        db.Integer,
        db.ForeignKey("assignments.id"),
        nullable=False
    )

    regiment_id = db.Column(
        db.Integer,
        db.ForeignKey("regiments.id"),
        nullable=False
    )

    data_inizio = db.Column(db.Date, nullable=False)
    # data fine potrebbe essere ancora in corso(=null)
    data_fine = db.Column(db.Date, nullable=True)

    profile = db.relationship("Profile", backref="profile_assignments")
    assignment = db.relationship("Assignment", backref="military_assignments")
    regiment = db.relationship("Regiment", backref="service_records")


# ==========================================
# STORICO CORSI
# ==========================================
# Collega il militare al corso presente nel catalogo.
class ProfileCourse(db.Model):
    __tablename__ = "profile_courses"

    id = db.Column(db.Integer, primary_key=True)

    profile_id = db.Column(
        db.Integer,
        db.ForeignKey("profiles.id"),
        nullable=False,
        index=True
    )

    course_id = db.Column(
        db.Integer,
        db.ForeignKey("courses.id"),
        nullable=False
    )

    data_inizio = db.Column(db.Date, nullable=False)
    data_fine = db.Column(db.Date, nullable=True)
    #profile_course.profile
    profile = db.relationship("Profile", backref="profile_courses")
    profile = db.relationship("Profile", backref="profile_courses")
    #profile_course.course
    course = db.relationship("Course", backref="military_courses")


# ==========================================
# STORICO QUALIFICHE E BREVETTI
# ==========================================
#Questo modello registra le qualifiche conseguite dai militari.
class ProfileQualification(db.Model):
    __tablename__ = "profile_qualifications"

    id = db.Column(db.Integer, primary_key=True)

    profile_id = db.Column(
        db.Integer,
        db.ForeignKey("profiles.id"),
        nullable=False,
        index=True
    )

    qualification_id = db.Column(
        db.Integer,
        db.ForeignKey("qualifications.id"),
        nullable=False
    )

    data_conseguimento = db.Column(db.Date, nullable=False)
    ente_rilasciante = db.Column(db.String(120), nullable=True)

    profile = db.relationship("Profile", backref="profile_qualifications")
    qualification = db.relationship(
        "Qualification",
        backref="military_qualifications"
    )


# ==========================================
# STORICO ONORIFICENZE
# ==========================================

class ProfileHonor(db.Model):
    __tablename__ = "profile_honors"

    id = db.Column(db.Integer, primary_key=True)

    profile_id = db.Column(
        db.Integer,
        db.ForeignKey("profiles.id"),
        nullable=False,
        index=True
    )

    honor_id = db.Column(
        db.Integer,
        db.ForeignKey("honors.id"),
        nullable=False
    )

    data_conferimento = db.Column(db.Date, nullable=False)
    motivazione = db.Column(db.Text, nullable=True)

    profile = db.relationship("Profile", backref="profile_honors")
    honor = db.relationship("Honor", backref="military_honors")

# ==========================================
# SEGNALAZIONI CARRIERA (ERRORI O DATI MANCANTI)
# ==========================================

class CareerReport(db.Model):
    __tablename__ = "career_reports"

    id = db.Column(db.Integer, primary_key=True)

    profile_id = db.Column(
        db.Integer,
        db.ForeignKey("profiles.id"),
        nullable=False,
        index=True
    )

    sezione = db.Column(db.String(50), nullable=False)
    tipo = db.Column(db.String(20), nullable=False)  # "correzione" o "aggiunta"
    target_id = db.Column(db.Integer, nullable=True)  # ID del record nella tabella della sezione
    descrizione = db.Column(db.Text, nullable=False)

    status = db.Column(
        db.String(20),
        nullable=False,
        default="in_attesa",
        index=True
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None)
    )

    reviewed_at = db.Column(db.DateTime, nullable=True)

    reviewed_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    admin_notes = db.Column(db.Text, nullable=True)

    profile = db.relationship("Profile")


# ==========================================
# ALLEGATI PROPOSTE
# ==========================================

class CareerProposalAttachment(db.Model):
    __tablename__ = "career_proposal_attachments"

    id = db.Column(db.Integer, primary_key=True)

    # Collegamento polimorfico alla proposta
    proposal_type = db.Column(
        db.String(50),
        nullable=False
    )

    proposal_id = db.Column(
        db.Integer,
        nullable=False
    )

    # Informazioni sul file
    nome_originale = db.Column(
        db.String(255),
        nullable=False
    )

    nome_file = db.Column(
        db.String(255),
        nullable=False
    )

    percorso = db.Column(
        db.String(500),
        nullable=False
    )

    dimensione = db.Column(
        db.Integer,
        nullable=False
    )

    estensione = db.Column(
        db.String(10),
        nullable=False
    )

    uploaded_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None)
    )


