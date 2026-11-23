"""Logique métier des paniers : publication (BF-20) et consultation (BF-01, BF-10)."""
from app.extensions import db
from app.models import Commerce, Commercant, Panier
from app.services.erreurs import ErreurMetier
from app.utils import maintenant


def publier_panier(commercant, titre, description, prix, valeur_estimee,
                   quantite, debut_retrait, fin_retrait):
    """Publie un panier pour le commerce du commerçant et le retourne.

    Règles appliquées : RG-2 (seul un commerçant publie), RG-3 (le panier
    est rattaché à son propre commerce), RG-6 (prix < valeur estimée),
    RG-1 (quantité positive) et cohérence du créneau de retrait.
    """
    if not isinstance(commercant, Commercant):
        raise ErreurMetier("Seul un commerçant peut publier un panier.")
    if not commercant.commerces:
        raise ErreurMetier("Aucun commerce n'est associé à ce compte.")
    if prix >= valeur_estimee:
        raise ErreurMetier("Le prix doit être inférieur à la valeur estimée.")
    if prix < 0:
        raise ErreurMetier("Le prix ne peut pas être négatif.")
    if quantite < 1:
        raise ErreurMetier("La quantité doit être d'au moins 1.")
    if fin_retrait <= debut_retrait:
        raise ErreurMetier("La fin du créneau doit suivre son début.")
    if fin_retrait <= maintenant():
        raise ErreurMetier("Le créneau de retrait est déjà terminé.")

    panier = Panier(
        titre=titre.strip(),
        description=description,
        prix=prix,
        valeur_estimee=valeur_estimee,
        quantite_restante=quantite,
        debut_retrait=debut_retrait,
        fin_retrait=fin_retrait,
        commerce=commercant.commerces[0],
    )
    db.session.add(panier)
    db.session.commit()
    return panier


def lister_paniers_disponibles(type_commerce=None, ville=None, prix_max=None,
                               commerce_ids=None):
    """Retourne les paniers publics, éventuellement filtrés (BF-01, BF-10, BF-40).

    Un panier est public s'il est actif, en stock et si son créneau de retrait
    n'est pas terminé. Les filtres vides sont ignorés.
    """
    requete = Panier.query.join(Commerce).filter(
        Panier.actif.is_(True),
        Panier.quantite_restante > 0,
        Panier.fin_retrait > maintenant(),
    )
    if type_commerce:
        requete = requete.filter(Commerce.type_commerce == type_commerce)
    if ville:
        requete = requete.filter(Commerce.ville.ilike(f"%{ville.strip()}%"))
    if prix_max is not None:
        requete = requete.filter(Panier.prix <= prix_max)
    if commerce_ids is not None:
        requete = requete.filter(Panier.commerce_id.in_(list(commerce_ids)))
    return requete.order_by(Panier.debut_retrait).all()
