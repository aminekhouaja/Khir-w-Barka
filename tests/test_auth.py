"""Tests des pages d'inscription, connexion et déconnexion."""
from app.models import Commerce, Utilisateur

CLIENT = {"role": "client", "nom": "Ali", "email": "ali@test.tn",
          "mot_de_passe": "motdepasse1", "confirmation": "motdepasse1",
          "type_commerce": "Café"}
COMMERCANT = {**CLIENT, "role": "commercant", "email": "m@test.tn",
              "nom_commerce": "Chez Test", "ville": "Tunis",
              "adresse": "3 rue du Test"}


def test_pages_accessibles(client_http):
    assert client_http.get("/auth/inscription").status_code == 200
    assert client_http.get("/auth/connexion").status_code == 200


def test_inscription_client_puis_connecte(client_http):
    rep = client_http.post("/auth/inscription", data=CLIENT)
    assert rep.status_code == 302
    page = client_http.get("/", follow_redirects=True)
    assert "Déconnexion" in page.get_data(as_text=True)
    assert Utilisateur.query.filter_by(email="ali@test.tn").one().role == "client"


def test_inscription_commercant_cree_commerce(client_http):
    rep = client_http.post("/auth/inscription", data=COMMERCANT)
    assert rep.headers["Location"].endswith("/paniers/mes-paniers")
    assert Commerce.query.filter_by(nom="Chez Test").count() == 1


def test_commercant_sans_commerce_affiche_erreurs(client_http):
    donnees = {**COMMERCANT, "nom_commerce": "", "ville": "", "adresse": ""}
    rep = client_http.post("/auth/inscription", data=donnees)
    assert rep.status_code == 200
    assert "Champ obligatoire" in rep.get_data(as_text=True)
    assert Utilisateur.query.count() == 0


def test_mots_de_passe_differents(client_http):
    rep = client_http.post("/auth/inscription",
                           data={**CLIENT, "confirmation": "autrechose1"})
    assert rep.status_code == 200
    assert Utilisateur.query.count() == 0


def test_mot_de_passe_trop_court(client_http):
    rep = client_http.post("/auth/inscription",
                           data={**CLIENT, "mot_de_passe": "abc",
                                 "confirmation": "abc"})
    assert rep.status_code == 200
    assert Utilisateur.query.count() == 0


def test_email_invalide(client_http):
    rep = client_http.post("/auth/inscription", data={**CLIENT, "email": "nope"})
    assert rep.status_code == 200
    assert Utilisateur.query.count() == 0


def test_email_deja_utilise_message(client_http):
    client_http.post("/auth/inscription", data=CLIENT)
    client_http.post("/auth/deconnexion")
    rep = client_http.post("/auth/inscription", data=CLIENT)
    assert "déjà utilisée" in rep.get_data(as_text=True)


def test_connexion_reussie_et_deconnexion(client_http, donnees):
    rep = client_http.post("/auth/connexion",
                           data={"email": "c@test.tn",
                                 "mot_de_passe": "secret123"})
    assert rep.status_code == 302
    page = client_http.get("/")
    assert "Déconnexion" in page.get_data(as_text=True)
    client_http.post("/auth/deconnexion")
    assert "Connexion" in client_http.get("/").get_data(as_text=True)


def test_connexion_mauvais_mot_de_passe(client_http, donnees):
    rep = client_http.post("/auth/connexion",
                           data={"email": "c@test.tn", "mot_de_passe": "faux"})
    assert rep.status_code == 200
    assert "incorrect" in rep.get_data(as_text=True)


def test_redirection_externe_ignoree(client_http, donnees):
    rep = client_http.post(
        "/auth/connexion?next=https://evil.example",
        data={"email": "c@test.tn", "mot_de_passe": "secret123"})
    assert "evil.example" not in rep.headers["Location"]


def test_redirection_interne_suivie(client_http, donnees):
    rep = client_http.post(
        "/auth/connexion?next=/paniers/mes-paniers",
        data={"email": "m@test.tn", "mot_de_passe": "secret123"})
    assert rep.headers["Location"].endswith("/paniers/mes-paniers")


def test_deconnexion_refuse_get(client_http):
    assert client_http.get("/auth/deconnexion").status_code == 405
