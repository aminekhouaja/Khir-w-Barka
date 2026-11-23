"""Tests des pages : avis, favoris et pages d'erreur."""
from app.extensions import db
from app.models import Avis, Client, Favori, Reservation
from app.services.reservations import confirmer_retrait, reserver_panier


def _connecter(client_http, email):
    client_http.post("/auth/connexion",
                     data={"email": email, "mot_de_passe": "secret123"})


def _retiree(donnees):
    res = reserver_panier(donnees["client"], donnees["panier"].id)
    confirmer_retrait(donnees["commercant"], res.code_retrait)
    return res


# ------------------------------------------------------------------- avis
def test_formulaire_de_note_visible_apres_retrait(client_http, donnees):
    res = _retiree(donnees)
    _connecter(client_http, "c@test.tn")
    page = client_http.get("/reservations/").get_data(as_text=True)
    assert f"/reservations/{res.id}/noter" in page


def test_notation_via_la_page(client_http, donnees):
    res = _retiree(donnees)
    _connecter(client_http, "c@test.tn")
    rep = client_http.post(f"/reservations/{res.id}/noter",
                           data={"note": "5", "commentaire": "Excellent"},
                           follow_redirects=True)
    assert "Merci pour votre avis" in rep.get_data(as_text=True)
    assert Avis.query.one().note == 5
    detail = client_http.get(f"/paniers/{donnees['panier'].id}")
    texte = detail.get_data(as_text=True)
    assert "5.0" in texte and "Excellent" in texte


def test_note_invalide_via_la_page(client_http, donnees):
    res = _retiree(donnees)
    _connecter(client_http, "c@test.tn")
    rep = client_http.post(f"/reservations/{res.id}/noter",
                           data={"note": "9"}, follow_redirects=True)
    assert "comprise entre 1 et 5" in rep.get_data(as_text=True)
    assert Avis.query.count() == 0


def test_noter_avant_retrait_message(client_http, donnees):
    res = reserver_panier(donnees["client"], donnees["panier"].id)
    _connecter(client_http, "c@test.tn")
    rep = client_http.post(f"/reservations/{res.id}/noter",
                           data={"note": "5"}, follow_redirects=True)
    assert "après le retrait" in rep.get_data(as_text=True)
    assert Avis.query.count() == 0


def test_noter_la_reservation_d_un_autre_403(client_http, donnees):
    res = _retiree(donnees)
    autre = Client(nom="Autre", email="autre@test.tn")
    autre.definir_mot_de_passe("secret123")
    db.session.add(autre)
    db.session.commit()
    _connecter(client_http, "autre@test.tn")
    rep = client_http.post(f"/reservations/{res.id}/noter", data={"note": "1"})
    assert rep.status_code == 403
    assert Avis.query.count() == 0


def test_commercant_et_visiteur_ne_peuvent_pas_noter(client_http, donnees):
    res = _retiree(donnees)
    assert client_http.post(f"/reservations/{res.id}/noter",
                            data={"note": "5"}).status_code == 302
    _connecter(client_http, "m@test.tn")
    assert client_http.post(f"/reservations/{res.id}/noter",
                            data={"note": "5"}).status_code == 403


def test_note_affichee_sur_l_accueil(client_http, donnees):
    from app.services.avis import noter_reservation
    res = _retiree(donnees)
    noter_reservation(donnees["client"], res.id, 4)
    donnees["panier"].quantite_restante = 1
    db.session.commit()
    assert "4.0" in client_http.get("/").get_data(as_text=True)


def test_avis_deja_donne_affiche_les_etoiles(client_http, donnees):
    from app.services.avis import noter_reservation
    res = _retiree(donnees)
    noter_reservation(donnees["client"], res.id, 3)
    _connecter(client_http, "c@test.tn")
    page = client_http.get("/reservations/").get_data(as_text=True)
    assert "★★★" in page and "/noter" not in page


# --------------------------------------------------------------- favoris
def test_favoris_reserves_aux_clients(client_http, donnees):
    cid = donnees["commerce"].id
    assert client_http.get("/favoris/").status_code == 302
    assert client_http.post(f"/favoris/{cid}/ajouter").status_code == 302
    _connecter(client_http, "m@test.tn")
    assert client_http.get("/favoris/").status_code == 403
    assert client_http.post(f"/favoris/{cid}/ajouter").status_code == 403


def test_ajouter_puis_retirer_un_favori(client_http, donnees):
    cid = donnees["commerce"].id
    _connecter(client_http, "c@test.tn")
    page = client_http.get(f"/paniers/{donnees['panier'].id}").get_data(as_text=True)
    assert "Ajouter aux favoris" in page

    rep = client_http.post(f"/favoris/{cid}/ajouter",
                           data={"retour": f"/paniers/{donnees['panier'].id}"},
                           follow_redirects=True)
    texte = rep.get_data(as_text=True)
    assert "ajouté à vos favoris" in texte and "Retirer des favoris" in texte
    assert Favori.query.count() == 1

    liste = client_http.get("/favoris/").get_data(as_text=True)
    assert "Boulangerie Test" in liste and "Panier test" in liste

    rep = client_http.post(f"/favoris/{cid}/retirer", follow_redirects=True)
    assert "retiré de vos favoris" in rep.get_data(as_text=True)
    assert Favori.query.count() == 0


def test_favoris_vide(client_http, donnees):
    _connecter(client_http, "c@test.tn")
    assert "pas encore de favori" in client_http.get("/favoris/").get_data(as_text=True)


def test_favori_sur_commerce_inexistant(client_http, donnees):
    _connecter(client_http, "c@test.tn")
    rep = client_http.post("/favoris/9999/ajouter", follow_redirects=True)
    assert "n'existe pas" in rep.get_data(as_text=True).replace("&#39;", "'")


def test_retour_externe_ignore(client_http, donnees):
    _connecter(client_http, "c@test.tn")
    rep = client_http.post(f"/favoris/{donnees['commerce'].id}/ajouter",
                           data={"retour": "https://evil.example"})
    assert "evil.example" not in rep.headers["Location"]
    rep = client_http.post(f"/favoris/{donnees['commerce'].id}/retirer",
                           data={"retour": "//evil.example"})
    assert "evil.example" not in rep.headers["Location"]


def test_les_paniers_epuises_ne_sont_pas_listes_en_favoris(client_http, donnees):
    _connecter(client_http, "c@test.tn")
    client_http.post(f"/favoris/{donnees['commerce'].id}/ajouter")
    donnees["panier"].quantite_restante = 0
    db.session.commit()
    page = client_http.get("/favoris/").get_data(as_text=True)
    assert "Aucun panier disponible" in page


# ---------------------------------------------------------------- erreurs
def test_page_404_en_francais(client_http):
    rep = client_http.get("/page-qui-n-existe-pas")
    assert rep.status_code == 404
    assert "Page introuvable" in rep.get_data(as_text=True)


def test_page_403_en_francais(client_http, donnees):
    _connecter(client_http, "c@test.tn")
    rep = client_http.get("/paniers/nouveau")
    assert rep.status_code == 403
    assert "Accès refusé" in rep.get_data(as_text=True)
    assert Reservation.query.count() == 0
