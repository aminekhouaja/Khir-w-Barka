"""Tests des filtres de l'accueil (BF-10) et de la liste publique (BF-40)."""
from datetime import timedelta

from app.extensions import db
from app.models import Commerce, Commercant, Panier
from app.services.paniers import lister_paniers_disponibles
from app.utils import maintenant


def _ajouter_panier(titre, type_commerce, ville, prix, **kw):
    m = Commercant(nom="M " + titre, email=f"{titre.replace(' ', '')}@t.tn")
    m.definir_mot_de_passe("secret123")
    commerce = Commerce(nom="Commerce " + titre, type_commerce=type_commerce,
                        ville=ville, commercant=m)
    panier = Panier(titre=titre, prix=prix, valeur_estimee=prix + 10,
                    quantite_restante=kw.get("quantite", 2),
                    actif=kw.get("actif", True),
                    debut_retrait=maintenant() + timedelta(hours=1),
                    fin_retrait=kw.get("fin", maintenant() + timedelta(hours=3)),
                    commerce=commerce)
    db.session.add_all([m, commerce, panier])
    db.session.commit()


def _titres(**filtres):
    return sorted(p.titre for p in lister_paniers_disponibles(**filtres))


def test_filtres(app):
    _ajouter_panier("Pain", "Boulangerie", "Tunis", 3.0)
    _ajouter_panier("Gateau", "Pâtisserie", "Sousse", 8.0)
    _ajouter_panier("Plat", "Restaurant", "Tunis", 12.0)
    assert _titres() == ["Gateau", "Pain", "Plat"]
    assert _titres(type_commerce="Pâtisserie") == ["Gateau"]
    assert _titres(ville="tunis") == ["Pain", "Plat"]
    assert _titres(prix_max=8.0) == ["Gateau", "Pain"]
    assert _titres(ville="Tunis", prix_max=5) == ["Pain"]
    assert _titres(ville="Gabès") == []


def test_liste_publique_masque_les_paniers_non_disponibles(app):
    _ajouter_panier("Visible", "Café", "Tunis", 3.0)
    _ajouter_panier("Epuise", "Café", "Tunis", 3.0, quantite=0)
    _ajouter_panier("Desactive", "Café", "Tunis", 3.0, actif=False)
    _ajouter_panier("Termine", "Café", "Tunis", 3.0,
                    fin=maintenant() - timedelta(minutes=1))
    assert _titres() == ["Visible"]


def test_accueil_avec_filtres_http(client_http, app):
    _ajouter_panier("Pain", "Boulangerie", "Tunis", 3.0)
    _ajouter_panier("Gateau", "Pâtisserie", "Sousse", 8.0)
    texte = client_http.get("/?type_commerce=Pâtisserie").get_data(as_text=True)
    assert "Gateau" in texte and "Pain" not in texte
    texte = client_http.get("/?prix_max=4,5").get_data(as_text=True)
    assert "Pain" in texte and "Gateau" not in texte


def test_prix_max_invalide_ignore(client_http, app):
    _ajouter_panier("Pain", "Boulangerie", "Tunis", 3.0)
    for valeur in ("abc", "-5"):
        rep = client_http.get(f"/?prix_max={valeur}")
        assert rep.status_code == 200
        assert "Pain" in rep.get_data(as_text=True)
