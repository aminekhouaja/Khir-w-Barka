"""Logique métier des avis : noter un commerce après un retrait (BF-14)."""
from sqlalchemy import func

from app.extensions import db
from app.models import Avis, Panier, Reservation, StatutReservation
from app.services.erreurs import ErreurAcces, ErreurMetier


def noter_reservation(client, reservation_id, note, commentaire=None):
    """Enregistre la note (1 à 5) d'un client sur une réservation retirée.

    Un seul avis par réservation. Seul le client concerné peut noter, et
    seulement après le retrait du panier.
    """
    reservation = db.session.get(Reservation, reservation_id)
    if reservation is None or reservation.client_id != client.id:
        raise ErreurAcces("Cette réservation n'est pas la vôtre.")
    if reservation.statut != StatutReservation.RETIREE:
        raise ErreurMetier("Vous pouvez noter un commerce après le retrait.")
    if reservation.avis is not None:
        raise ErreurMetier("Vous avez déjà noté cette réservation.")
    if not isinstance(note, int) or not 1 <= note <= 5:
        raise ErreurMetier("La note doit être comprise entre 1 et 5.")

    commentaire = (commentaire or "").strip() or None
    avis = Avis(note=note, commentaire=commentaire, reservation=reservation)
    db.session.add(avis)
    db.session.commit()
    return avis


def statistiques_commerces(commerce_ids):
    """Retourne {id_commerce: (note_moyenne, nombre_d_avis)} en une requête.

    Les commerces sans avis sont absents du dictionnaire.
    """
    if not commerce_ids:
        return {}
    lignes = (
        db.session.query(Panier.commerce_id, func.avg(Avis.note),
                         func.count(Avis.id))
        .select_from(Avis)
        .join(Reservation, Reservation.id == Avis.reservation_id)
        .join(Panier, Panier.id == Reservation.panier_id)
        .filter(Panier.commerce_id.in_(list(commerce_ids)))
        .group_by(Panier.commerce_id)
        .all()
    )
    return {cid: (round(moyenne, 1), nombre) for cid, moyenne, nombre in lignes}


def avis_recents(commerce_id, limite=3):
    """Derniers avis d'un commerce qui comportent un commentaire."""
    return (
        Avis.query.join(Reservation, Reservation.id == Avis.reservation_id)
        .join(Panier, Panier.id == Reservation.panier_id)
        .filter(Panier.commerce_id == commerce_id, Avis.commentaire.isnot(None))
        .order_by(Avis.cree_le.desc(), Avis.id.desc())
        .limit(limite)
        .all()
    )
