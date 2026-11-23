"""Logique métier des favoris : suivre des commerces (BF-15)."""
from app.extensions import db
from app.models import Client, Commerce, Favori
from app.services.erreurs import ErreurMetier


def _verifier(client, commerce_id):
    """Contrôle le rôle (RG-2) et l'existence du commerce ; le retourne."""
    if not isinstance(client, Client):
        raise ErreurMetier("Seul un client peut gérer des favoris.")
    commerce = db.session.get(Commerce, commerce_id)
    if commerce is None:
        raise ErreurMetier("Ce commerce n'existe pas.")
    return commerce


def est_favori(client, commerce_id):
    """Vrai si le commerce figure dans les favoris du client."""
    return (
        Favori.query.filter_by(client_id=client.id,
                               commerce_id=commerce_id).first() is not None
    )


def ajouter_favori(client, commerce_id):
    """Ajoute un commerce aux favoris. Sans effet s'il y est déjà."""
    _verifier(client, commerce_id)
    if not est_favori(client, commerce_id):
        db.session.add(Favori(client_id=client.id, commerce_id=commerce_id))
        db.session.commit()


def retirer_favori(client, commerce_id):
    """Retire un commerce des favoris. Sans effet s'il n'y est pas."""
    _verifier(client, commerce_id)
    Favori.query.filter_by(client_id=client.id,
                           commerce_id=commerce_id).delete()
    db.session.commit()


def favoris_du_client(client):
    """Commerces favoris du client, par ordre alphabétique."""
    return (
        Commerce.query.join(Favori, Favori.commerce_id == Commerce.id)
        .filter(Favori.client_id == client.id)
        .order_by(Commerce.nom)
        .all()
    )
