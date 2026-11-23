"""Logique métier des réservations : réserver, annuler, confirmer le retrait.

Règles appliquées : RG-1 (stock jamais négatif), RG-2 (seul un client réserve),
RG-3 (un commerçant ne gère que ses réservations), RG-4 (pas de doublon),
RG-5 (annulation avant le début du créneau) et BNF-08 (pas de sur-réservation).
"""
from sqlalchemy import update

from app.extensions import db
from app.models import Client, Commerce, Panier, Reservation, StatutReservation
from app.services.erreurs import ErreurAcces, ErreurMetier
from app.utils import maintenant


def _a_deja_reserve(client, panier_id):
    """Vrai si le client a une réservation non annulée pour ce panier (RG-4).

    Une réservation annulée n'empêche pas de réserver à nouveau.
    """
    return (
        Reservation.query.filter(
            Reservation.client_id == client.id,
            Reservation.panier_id == panier_id,
            Reservation.statut != StatutReservation.ANNULEE,
        ).first()
        is not None
    )


def reserver_panier(client, panier_id):
    """Réserve un exemplaire du panier pour le client et retourne la réservation.

    Le stock est diminué par une seule instruction conditionnelle
    (``quantite_restante > 0``) : même si deux clients réservent le dernier
    exemplaire en même temps, un seul des deux obtient la mise à jour (BNF-08).
    """
    if not isinstance(client, Client):
        raise ErreurMetier("Seul un client peut réserver un panier.")
    if db.session.get(Panier, panier_id) is None:
        raise ErreurMetier("Ce panier n'existe pas.")
    if _a_deja_reserve(client, panier_id):
        raise ErreurMetier("Vous avez déjà réservé ce panier.")

    resultat = db.session.execute(
        update(Panier)
        .where(
            Panier.id == panier_id,
            Panier.actif.is_(True),
            Panier.quantite_restante > 0,
            Panier.fin_retrait > maintenant(),
        )
        .values(quantite_restante=Panier.quantite_restante - 1)
        .execution_options(synchronize_session=False)
    )
    if resultat.rowcount == 0:
        db.session.rollback()
        raise ErreurMetier("Ce panier n'est plus disponible.")

    # Deuxième contrôle, après avoir verrouillé la ligne : protège contre deux
    # demandes simultanées du même client.
    if _a_deja_reserve(client, panier_id):
        db.session.rollback()
        raise ErreurMetier("Vous avez déjà réservé ce panier.")

    reservation = Reservation(panier_id=panier_id, client_id=client.id)
    db.session.add(reservation)
    db.session.commit()
    return reservation


def annuler_reservation(client, reservation_id):
    """Annule une réservation du client avant le début du créneau (RG-5).

    La quantité est restituée au panier (BF-13).
    """
    reservation = db.session.get(Reservation, reservation_id)
    if reservation is None or reservation.client_id != client.id:
        raise ErreurAcces("Cette réservation n'est pas la vôtre.")
    if reservation.statut != StatutReservation.RESERVEE:
        raise ErreurMetier("Cette réservation ne peut plus être annulée.")
    if maintenant() >= reservation.panier.debut_retrait:
        raise ErreurMetier(
            "Le créneau de retrait a commencé : l'annulation n'est plus possible."
        )

    reservation.statut = StatutReservation.ANNULEE
    db.session.execute(
        update(Panier)
        .where(Panier.id == reservation.panier_id)
        .values(quantite_restante=Panier.quantite_restante + 1)
        .execution_options(synchronize_session=False)
    )
    db.session.commit()
    return reservation


def reservations_du_client(client):
    """Réservations d'un client, les plus récentes d'abord (BF-12)."""
    return client.reservations.order_by(Reservation.cree_le.desc()).all()


def reservations_du_commercant(commercant):
    """Réservations des paniers de ce commerçant seulement (BF-22, RG-3)."""
    return (
        Reservation.query.join(Panier)
        .join(Commerce)
        .filter(Commerce.commercant_id == commercant.id)
        .order_by(Reservation.cree_le.desc())
        .all()
    )


def confirmer_retrait(commercant, code):
    """Confirme le retrait grâce au code présenté par le client (BF-23, BF-30).

    Le paiement en espèces est enregistré en même temps. Un code qui
    appartient au panier d'un autre commerçant est traité comme inconnu.
    """
    code = (code or "").strip().upper()
    base = (
        Reservation.query.join(Panier)
        .join(Commerce)
        .filter(Reservation.code_retrait == code,
                Commerce.commercant_id == commercant.id)
    )
    reservation = base.filter(
        Reservation.statut == StatutReservation.RESERVEE
    ).first() or base.first()
    if reservation is None:
        raise ErreurMetier("Code inconnu pour vos paniers.")
    if reservation.statut != StatutReservation.RESERVEE:
        raise ErreurMetier(
            f"Cette réservation est déjà « {reservation.statut.value} »."
        )

    reservation.statut = StatutReservation.RETIREE
    reservation.paye = True
    db.session.commit()
    return reservation
