"""Modèles de données (conforme au diagramme de classes du dossier de conception).

Héritage à table unique : Client et Commerçant sont stockés dans la table
« utilisateur ». La colonne « role » sert de discriminant.
"""
import enum

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager
from app.utils import generer_code_retrait, maintenant


class StatutReservation(enum.Enum):
    """États possibles d'une réservation."""

    RESERVEE = "Réservée"
    RETIREE = "Retirée"
    ANNULEE = "Annulée"
    NON_PRESENTE = "Non présenté"


class Utilisateur(UserMixin, db.Model):
    """Classe parente des utilisateurs (jamais instanciée directement)."""

    __tablename__ = "utilisateur"

    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    mot_de_passe_hash = db.Column(db.String(256), nullable=False)
    telephone = db.Column(db.String(20))
    role = db.Column(db.String(20), nullable=False)

    __mapper_args__ = {"polymorphic_on": role}

    def definir_mot_de_passe(self, mot_de_passe):
        """Stocke uniquement le hachage salé du mot de passe (BNF-02)."""
        self.mot_de_passe_hash = generate_password_hash(mot_de_passe)

    def verifier_mot_de_passe(self, mot_de_passe):
        """Retourne True si le mot de passe correspond au hachage stocké."""
        return check_password_hash(self.mot_de_passe_hash, mot_de_passe)

    def __repr__(self):
        return f"<{type(self).__name__} {self.email}>"


class Client(Utilisateur):
    """Utilisateur qui réserve des paniers."""

    __mapper_args__ = {"polymorphic_identity": "client"}

    reservations = db.relationship(
        "Reservation", back_populates="client", lazy="dynamic"
    )
    favoris = db.relationship(
        "Favori", back_populates="client", cascade="all, delete-orphan"
    )


class Commercant(Utilisateur):
    """Utilisateur qui publie des paniers et confirme les retraits."""

    __mapper_args__ = {"polymorphic_identity": "commercant"}

    commerces = db.relationship(
        "Commerce", back_populates="commercant", cascade="all, delete-orphan"
    )


class Commerce(db.Model):
    """Commerce (restaurant, pâtisserie, boulangerie...) d'un commerçant."""

    __tablename__ = "commerce"

    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    type_commerce = db.Column(db.String(50), nullable=False)
    ville = db.Column(db.String(60), nullable=False)
    adresse = db.Column(db.String(200))
    commercant_id = db.Column(
        db.Integer, db.ForeignKey("utilisateur.id"), nullable=False
    )

    commercant = db.relationship("Commercant", back_populates="commerces")
    paniers = db.relationship(
        "Panier", back_populates="commerce", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Commerce {self.nom}>"


class Panier(db.Model):
    """Panier surprise mis en vente par un commerce."""

    __tablename__ = "panier"

    id = db.Column(db.Integer, primary_key=True)
    titre = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    prix = db.Column(db.Float, nullable=False)
    valeur_estimee = db.Column(db.Float, nullable=False)
    quantite_restante = db.Column(db.Integer, nullable=False)
    debut_retrait = db.Column(db.DateTime, nullable=False)
    fin_retrait = db.Column(db.DateTime, nullable=False)
    actif = db.Column(db.Boolean, nullable=False, default=True)
    commerce_id = db.Column(
        db.Integer, db.ForeignKey("commerce.id"), nullable=False
    )

    commerce = db.relationship("Commerce", back_populates="paniers")
    reservations = db.relationship("Reservation", back_populates="panier")

    # RG-1 : la quantité n'est jamais négative ; RG-6 : prix < valeur estimée.
    __table_args__ = (
        db.CheckConstraint("quantite_restante >= 0", name="ck_quantite_positive"),
        db.CheckConstraint("prix < valeur_estimee", name="ck_prix_inferieur_valeur"),
    )

    def est_disponible(self, a_la_date=None):
        """Vrai si le panier est actif, en stock et son créneau n'est pas fini."""
        a_la_date = a_la_date or maintenant()
        return (
            self.actif
            and self.quantite_restante > 0
            and a_la_date < self.fin_retrait
        )

    def __repr__(self):
        return f"<Panier {self.titre}>"


class Reservation(db.Model):
    """Réservation d'un panier par un client."""

    __tablename__ = "reservation"

    id = db.Column(db.Integer, primary_key=True)
    code_retrait = db.Column(
        db.String(10), nullable=False, default=generer_code_retrait, index=True
    )
    statut = db.Column(
        db.Enum(StatutReservation, native_enum=False),
        nullable=False,
        default=StatutReservation.RESERVEE,
    )
    paye = db.Column(db.Boolean, nullable=False, default=False)
    cree_le = db.Column(db.DateTime, nullable=False, default=maintenant)
    panier_id = db.Column(db.Integer, db.ForeignKey("panier.id"), nullable=False)
    client_id = db.Column(
        db.Integer, db.ForeignKey("utilisateur.id"), nullable=False
    )

    panier = db.relationship("Panier", back_populates="reservations")
    client = db.relationship("Client", back_populates="reservations")
    avis = db.relationship(
        "Avis", back_populates="reservation", uselist=False,
        cascade="all, delete-orphan",
    )

    # RG-4 (un client ne réserve pas deux fois le même panier) est contrôlée
    # dans le service de réservation (sprint 2) et non par une contrainte
    # d'unicité : une réservation annulée doit pouvoir être refaite.

    def __repr__(self):
        return f"<Reservation {self.code_retrait} {self.statut.name}>"


class Avis(db.Model):
    """Note laissée par un client après le retrait (priorité Should)."""

    __tablename__ = "avis"

    id = db.Column(db.Integer, primary_key=True)
    note = db.Column(db.Integer, nullable=False)
    commentaire = db.Column(db.String(500))
    cree_le = db.Column(db.DateTime, nullable=False, default=maintenant)
    reservation_id = db.Column(
        db.Integer, db.ForeignKey("reservation.id"), nullable=False, unique=True
    )

    reservation = db.relationship("Reservation", back_populates="avis")

    __table_args__ = (
        db.CheckConstraint("note BETWEEN 1 AND 5", name="ck_note_1_a_5"),
    )


class Favori(db.Model):
    """Commerce ajouté aux favoris d'un client (priorité Should)."""

    __tablename__ = "favori"

    id = db.Column(db.Integer, primary_key=True)
    ajoute_le = db.Column(db.DateTime, nullable=False, default=maintenant)
    client_id = db.Column(
        db.Integer, db.ForeignKey("utilisateur.id"), nullable=False
    )
    commerce_id = db.Column(
        db.Integer, db.ForeignKey("commerce.id"), nullable=False
    )

    client = db.relationship("Client", back_populates="favoris")
    commerce = db.relationship("Commerce")

    __table_args__ = (
        db.UniqueConstraint("client_id", "commerce_id", name="uq_favori"),
    )


@login_manager.user_loader
def charger_utilisateur(user_id):
    """Recharge l'utilisateur connecté (Client ou Commerçant) depuis la session."""
    return db.session.get(Utilisateur, int(user_id))
