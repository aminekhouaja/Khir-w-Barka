"""Routes des paniers : publication et suivi côté commerçant (sprint 1)."""
from flask import flash, redirect, render_template, url_for
from flask_login import current_user

from app.decorators import role_requis
from app.models import Panier
from app.paniers import bp
from app.paniers.forms import PanierForm
from app.services.erreurs import ErreurMetier
from app.services.paniers import publier_panier


@bp.route("/nouveau", methods=["GET", "POST"])
@role_requis("commercant")
def nouveau():
    """Formulaire de publication d'un panier (BF-20, RG-2, RG-3)."""
    form = PanierForm()
    if form.validate_on_submit():
        try:
            publier_panier(
                current_user,
                titre=form.titre.data,
                description=form.description.data,
                prix=form.prix.data,
                valeur_estimee=form.valeur_estimee.data,
                quantite=form.quantite.data,
                debut_retrait=form.debut_retrait.data,
                fin_retrait=form.fin_retrait.data,
            )
        except ErreurMetier as erreur:
            flash(str(erreur), "danger")
        else:
            flash("Votre panier est publié.", "success")
            return redirect(url_for("paniers.mes_paniers"))
    return render_template("paniers/nouveau.html", form=form)


@bp.route("/mes-paniers")
@role_requis("commercant")
def mes_paniers():
    """Liste des paniers du commerçant connecté (RG-3 : seulement les siens)."""
    commerce_ids = [c.id for c in current_user.commerces]
    paniers = (
        Panier.query.filter(Panier.commerce_id.in_(commerce_ids))
        .order_by(Panier.debut_retrait.desc())
        .all()
    )
    return render_template("paniers/mes_paniers.html", paniers=paniers)
