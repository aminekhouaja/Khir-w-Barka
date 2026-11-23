"""Routes des réservations : réserver, annuler, confirmer le retrait."""
from flask import abort, flash, redirect, render_template, url_for
from flask_login import current_user

from app.decorators import role_requis
from app.reservations import bp
from app.reservations.forms import AvisForm, RetraitForm
from app.services.avis import noter_reservation
from app.services.erreurs import ErreurAcces, ErreurMetier
from app.services.reservations import (annuler_reservation, confirmer_retrait,
                                       reservations_du_client,
                                       reservations_du_commercant,
                                       reserver_panier)
from app.utils import maintenant


@bp.route("/reserver/<int:panier_id>", methods=["POST"])
@role_requis("client")
def reserver(panier_id):
    """Réserve un panier pour le client connecté (BF-11, RG-2, RG-4)."""
    try:
        reservation = reserver_panier(current_user, panier_id)
    except ErreurMetier as erreur:
        flash(str(erreur), "danger")
        return redirect(url_for("paniers.detail", panier_id=panier_id))
    flash(f"Panier réservé ! Votre code de retrait : {reservation.code_retrait}",
          "success")
    return redirect(url_for("reservations.mes_reservations"))


@bp.route("/")
@role_requis("client")
def mes_reservations():
    """Réservations du client connecté (BF-12)."""
    return render_template(
        "reservations/mes_reservations.html",
        reservations=reservations_du_client(current_user),
        maintenant=maintenant(),
    )


@bp.route("/<int:reservation_id>/annuler", methods=["POST"])
@role_requis("client")
def annuler(reservation_id):
    """Annule une réservation du client (BF-13, RG-5)."""
    try:
        annuler_reservation(current_user, reservation_id)
    except ErreurAcces:
        abort(403)
    except ErreurMetier as erreur:
        flash(str(erreur), "danger")
    else:
        flash("Réservation annulée.", "info")
    return redirect(url_for("reservations.mes_reservations"))


@bp.route("/<int:reservation_id>/noter", methods=["POST"])
@role_requis("client")
def noter(reservation_id):
    """Note le commerce après le retrait d'un panier (BF-14)."""
    form = AvisForm()
    if not form.validate_on_submit():
        flash("La note doit être comprise entre 1 et 5.", "danger")
        return redirect(url_for("reservations.mes_reservations"))
    try:
        noter_reservation(current_user, reservation_id, form.note.data,
                          form.commentaire.data)
    except ErreurAcces:
        abort(403)
    except ErreurMetier as erreur:
        flash(str(erreur), "danger")
    else:
        flash("Merci pour votre avis !", "success")
    return redirect(url_for("reservations.mes_reservations"))


@bp.route("/commerce", methods=["GET", "POST"])
@role_requis("commercant")
def reservations_commerce():
    """Réservations des paniers du commerçant et confirmation du retrait."""
    form = RetraitForm()
    if form.validate_on_submit():
        try:
            reservation = confirmer_retrait(current_user, form.code.data)
        except ErreurMetier as erreur:
            flash(str(erreur), "danger")
        else:
            flash(f"Retrait confirmé pour {reservation.client.nom} "
                  f"(paiement en espèces enregistré).", "success")
            return redirect(url_for("reservations.reservations_commerce"))
    return render_template(
        "reservations/commerce.html", form=form,
        reservations=reservations_du_commercant(current_user),
    )
