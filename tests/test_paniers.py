"""Tests des routes de publication de paniers (BF-20, RG-2, RG-3, BNF-03)."""
from datetime import timedelta

from app.models import Panier
from app.utils import maintenant


def _connecter(client_http, email):
    client_http.post("/auth/connexion",
                     data={"email": email, "mot_de_passe": "secret123"})


def _formulaire(**modifs):
    debut = maintenant() + timedelta(hours=2)
    data = {"titre": "Panier du soir", "description": "Surprise", "prix": "4",
            "valeur_estimee": "12", "quantite": "3",
            "debut_retrait": debut.strftime("%Y-%m-%dT%H:%M"),
            "fin_retrait": (debut + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M")}
    data.update(modifs)
    return data


def test_visiteur_redirige_vers_connexion(client_http):
    rep = client_http.get("/paniers/nouveau")
    assert rep.status_code == 302
    assert "/auth/connexion" in rep.headers["Location"]


def test_client_recoit_403(client_http, donnees):
    _connecter(client_http, "c@test.tn")
    assert client_http.get("/paniers/nouveau").status_code == 403
    assert client_http.post("/paniers/nouveau", data=_formulaire()).status_code == 403
    assert client_http.get("/paniers/mes-paniers").status_code == 403


def test_commercant_publie_un_panier(client_http, donnees):
    _connecter(client_http, "m@test.tn")
    avant = Panier.query.count()
    rep = client_http.post("/paniers/nouveau", data=_formulaire())
    assert rep.status_code == 302
    assert Panier.query.count() == avant + 1
    nouveau = Panier.query.filter_by(titre="Panier du soir").one()
    assert nouveau.commerce_id == donnees["commerce"].id  # RG-3
    assert nouveau.quantite_restante == 3


def test_prix_superieur_a_la_valeur_refuse(client_http, donnees):
    _connecter(client_http, "m@test.tn")
    rep = client_http.post("/paniers/nouveau",
                           data=_formulaire(prix="15", valeur_estimee="12"))
    assert rep.status_code == 200
    assert "inférieur" in rep.get_data(as_text=True)
    assert Panier.query.filter_by(titre="Panier du soir").count() == 0


def test_champ_manquant_refuse(client_http, donnees):
    _connecter(client_http, "m@test.tn")
    rep = client_http.post("/paniers/nouveau", data=_formulaire(titre=""))
    assert rep.status_code == 200
    assert Panier.query.filter_by(titre="").count() == 0


def test_mes_paniers_affiche_seulement_les_siens(client_http, donnees):
    from app.extensions import db
    from app.models import Commerce, Commercant, Panier as P
    autre = Commercant(nom="Autre", email="autre@test.tn")
    autre.definir_mot_de_passe("secret123")
    commerce = Commerce(nom="Autre commerce", type_commerce="Café",
                        ville="Sfax", commercant=autre)
    db.session.add_all([autre, commerce, P(
        titre="Panier de l'autre", prix=1.0, valeur_estimee=3.0,
        quantite_restante=1, commerce=commerce,
        debut_retrait=maintenant(), fin_retrait=maintenant() + timedelta(hours=1))])
    db.session.commit()
    _connecter(client_http, "m@test.tn")
    html = client_http.get("/paniers/mes-paniers").get_data(as_text=True)
    assert "Panier test" in html
    assert "Panier de l&#39;autre" not in html and "Panier de l'autre" not in html
