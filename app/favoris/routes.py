"""Routes des favoris : liste, ajout, retrait (BF-15)."""
from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.decorators import role_requis
from app.favoris import bp
from app.services.avis import statistiques_commerces
from app.services.erreurs import ErreurMetier
from app.services.favoris import (ajouter_favori, favoris_du_client,
                                  retirer_favori)
from app.services.paniers import lister_paniers_disponibles


def _retour():
    """Adresse de retour : la page d'origine si elle est interne au site."""
    cible = request.form.get("retour", "")
    if cible.startswith("/") and not cible.startswith("//"):
        return cible
    return url_for("favoris.mes_favoris")


@bp.route("/")
@role_requis("client")
def mes_favoris():
    """Commerces favoris du client, avec leurs paniers disponibles."""
    commerces = favoris_du_client(current_user)
    ids = [c.id for c in commerces]
    paniers = lister_paniers_disponibles(commerce_ids=ids) if ids else []
    return render_template(
        "favoris/liste.html", commerces=commerces, paniers=paniers,
        stats=statistiques_commerces(ids),
    )


@bp.route("/<int:commerce_id>/ajouter", methods=["POST"])
@role_requis("client")
def ajouter(commerce_id):
    """Ajoute un commerce aux favoris."""
    try:
        ajouter_favori(current_user, commerce_id)
    except ErreurMetier as erreur:
        flash(str(erreur), "danger")
    else:
        flash("Commerce ajouté à vos favoris.", "success")
    return redirect(_retour())


@bp.route("/<int:commerce_id>/retirer", methods=["POST"])
@role_requis("client")
def retirer(commerce_id):
    """Retire un commerce des favoris."""
    try:
        retirer_favori(current_user, commerce_id)
    except ErreurMetier as erreur:
        flash(str(erreur), "danger")
    else:
        flash("Commerce retiré de vos favoris.", "info")
    return redirect(_retour())
