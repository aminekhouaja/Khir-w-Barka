"""Tests des pages : l'accueil est accessible sans compte (BF-01)."""


def test_accueil_sans_panier(client_http):
    reponse = client_http.get("/")
    assert reponse.status_code == 200
    assert "Aucun panier disponible" in reponse.get_data(as_text=True)


def test_accueil_affiche_les_paniers(client_http, donnees):
    reponse = client_http.get("/")
    texte = reponse.get_data(as_text=True)
    assert reponse.status_code == 200
    assert "Panier test" in texte
    assert "Boulangerie Test" in texte


def test_accueil_masque_les_paniers_epuises(client_http, donnees):
    from app.extensions import db
    donnees["panier"].quantite_restante = 0
    db.session.commit()
    texte = client_http.get("/").get_data(as_text=True)
    assert "Panier test" not in texte
