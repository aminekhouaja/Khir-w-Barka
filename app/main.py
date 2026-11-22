"""Pages générales : accueil (liste des paniers disponibles, accessible sans compte)."""
from flask import Blueprint, render_template

from app.models import Panier
from app.utils import maintenant

bp = Blueprint("main", __name__)


@bp.route("/")
def accueil():
    """Affiche les paniers disponibles (BF-01) ; version provisoire du sprint 0."""
    paniers = (
        Panier.query.filter(
            Panier.actif.is_(True),
            Panier.quantite_restante > 0,
            Panier.fin_retrait > maintenant(),
        )
        .order_by(Panier.debut_retrait)
        .all()
    )
    return render_template("index.html", paniers=paniers)
