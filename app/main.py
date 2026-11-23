"""Pages générales : accueil avec filtres (accessible sans compte)."""
from flask import Blueprint, render_template, request

from app.auth.forms import TYPES_COMMERCE
from app.services.avis import statistiques_commerces
from app.services.paniers import lister_paniers_disponibles

bp = Blueprint("main", __name__)


def _prix_max():
    """Lit le filtre « prix maximum » ; une valeur invalide est ignorée."""
    try:
        valeur = float(request.args.get("prix_max", "").replace(",", "."))
    except ValueError:
        return None
    return valeur if valeur >= 0 else None


def _resume(paniers):
    """Chiffres de la bannière : paniers à sauver et économies possibles."""
    return {
        "paniers": sum(p.quantite_restante for p in paniers),
        "economies": round(sum((p.valeur_estimee - p.prix) * p.quantite_restante
                               for p in paniers)),
        "commerces": len({p.commerce_id for p in paniers}),
    }


@bp.route("/")
def accueil():
    """Liste des paniers disponibles avec filtres (BF-01, BF-10)."""
    type_commerce = request.args.get("type_commerce") or None
    ville = request.args.get("ville", "").strip() or None
    prix_max = _prix_max()
    paniers = lister_paniers_disponibles(type_commerce, ville, prix_max)
    stats = statistiques_commerces({p.commerce_id for p in paniers})
    return render_template(
        "index.html", paniers=paniers, types=TYPES_COMMERCE, stats=stats,
        resume=_resume(lister_paniers_disponibles()),
        filtres={"type_commerce": type_commerce or "", "ville": ville or "",
                 "prix_max": request.args.get("prix_max", "")},
    )
