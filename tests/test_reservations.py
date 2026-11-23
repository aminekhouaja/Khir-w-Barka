"""Tests des pages de réservation, d'annulation et de retrait."""
from datetime import timedelta

from app.extensions import db
from app.models import Panier, Reservation, StatutReservation
from app.utils import maintenant


def _connecter(client_http, email):
    client_http.post("/auth/connexion",
                     data={"email": email, "mot_de_passe": "secret123"})


def test_detail_accessible_sans_compte(client_http, donnees):
    rep = client_http.get(f"/paniers/{donnees['panier'].id}")
    texte = rep.get_data(as_text=True)
    assert rep.status_code == 200
    assert "Panier test" in texte
    assert "Se connecter pour réserver" in texte


def test_detail_inexistant_404(client_http):
    assert client_http.get("/paniers/9999").status_code == 404


def test_detail_panier_termine_non_reservable(client_http, donnees):
    donnees["panier"].fin_retrait = maintenant() - timedelta(minutes=1)
    db.session.commit()
    texte = client_http.get(f"/paniers/{donnees['panier'].id}").get_data(as_text=True)
    assert "n'est plus disponible" in texte or "n&#39;est plus disponible" in texte


def test_visiteur_ne_peut_pas_reserver(client_http, donnees):
    rep = client_http.post(f"/reservations/reserver/{donnees['panier'].id}")
    assert rep.status_code == 302
    assert "/auth/connexion" in rep.headers["Location"]


def test_commercant_ne_peut_pas_reserver(client_http, donnees):
    _connecter(client_http, "m@test.tn")
    rep = client_http.post(f"/reservations/reserver/{donnees['panier'].id}")
    assert rep.status_code == 403


def test_parcours_reservation_client(client_http, donnees):
    _connecter(client_http, "c@test.tn")
    rep = client_http.post(f"/reservations/reserver/{donnees['panier'].id}",
                           follow_redirects=True)
    texte = rep.get_data(as_text=True)
    assert "Panier réservé" in texte
    res = Reservation.query.one()
    assert res.code_retrait in texte
    assert db.session.get(Panier, donnees["panier"].id).quantite_restante == 1


def test_double_reservation_message(client_http, donnees):
    _connecter(client_http, "c@test.tn")
    url = f"/reservations/reserver/{donnees['panier'].id}"
    client_http.post(url)
    rep = client_http.post(url, follow_redirects=True)
    assert "déjà réservé" in rep.get_data(as_text=True)
    assert Reservation.query.count() == 1


def test_annulation_par_le_client(client_http, donnees):
    _connecter(client_http, "c@test.tn")
    client_http.post(f"/reservations/reserver/{donnees['panier'].id}")
    res = Reservation.query.one()
    rep = client_http.post(f"/reservations/{res.id}/annuler",
                           follow_redirects=True)
    assert "Réservation annulée" in rep.get_data(as_text=True)
    assert db.session.get(Reservation, res.id).statut == StatutReservation.ANNULEE
    assert db.session.get(Panier, donnees["panier"].id).quantite_restante == 2


def test_annulation_apres_debut_refusee(client_http, donnees):
    _connecter(client_http, "c@test.tn")
    client_http.post(f"/reservations/reserver/{donnees['panier'].id}")
    donnees["panier"].debut_retrait = maintenant() - timedelta(minutes=5)
    db.session.commit()
    res = Reservation.query.one()
    rep = client_http.post(f"/reservations/{res.id}/annuler",
                           follow_redirects=True)
    assert "annulation n'est plus possible" in rep.get_data(as_text=True).replace(
        "&#39;", "'")
    assert db.session.get(Reservation, res.id).statut == StatutReservation.RESERVEE


def test_annuler_la_reservation_d_un_autre_403(client_http, donnees):
    from app.models import Client
    autre = Client(nom="Autre", email="autre@test.tn")
    autre.definir_mot_de_passe("secret123")
    db.session.add(autre)
    db.session.commit()
    _connecter(client_http, "c@test.tn")
    client_http.post(f"/reservations/reserver/{donnees['panier'].id}")
    res = Reservation.query.one()
    client_http.post("/auth/deconnexion")
    _connecter(client_http, "autre@test.tn")
    assert client_http.post(f"/reservations/{res.id}/annuler").status_code == 403
    assert db.session.get(Reservation, res.id).statut == StatutReservation.RESERVEE


def test_pages_reservations_protegees(client_http, donnees):
    assert client_http.get("/reservations/").status_code == 302
    assert client_http.get("/reservations/commerce").status_code == 302
    _connecter(client_http, "c@test.tn")
    assert client_http.get("/reservations/").status_code == 200
    assert client_http.get("/reservations/commerce").status_code == 403


def test_page_commercant_et_confirmation_du_retrait(client_http, donnees):
    _connecter(client_http, "c@test.tn")
    client_http.post(f"/reservations/reserver/{donnees['panier'].id}")
    res = Reservation.query.one()
    client_http.post("/auth/deconnexion")

    _connecter(client_http, "m@test.tn")
    page = client_http.get("/reservations/commerce").get_data(as_text=True)
    assert res.code_retrait in page and "Client Test" in page

    rep = client_http.post("/reservations/commerce",
                           data={"code": res.code_retrait.lower()},
                           follow_redirects=True)
    assert "Retrait confirmé pour Client Test" in rep.get_data(as_text=True)
    res = db.session.get(Reservation, res.id)
    assert res.statut == StatutReservation.RETIREE and res.paye


def test_code_invalide_message(client_http, donnees):
    _connecter(client_http, "m@test.tn")
    rep = client_http.post("/reservations/commerce", data={"code": "ZZZZZZ"})
    assert "Code inconnu" in rep.get_data(as_text=True)


def test_code_vide_refuse(client_http, donnees):
    _connecter(client_http, "m@test.tn")
    rep = client_http.post("/reservations/commerce", data={"code": ""})
    assert rep.status_code == 200


def test_mes_reservations_affiche_le_bouton_annuler(client_http, donnees):
    _connecter(client_http, "c@test.tn")
    client_http.post(f"/reservations/reserver/{donnees['panier'].id}")
    page = client_http.get("/reservations/").get_data(as_text=True)
    assert "Annuler" in page and "Panier test" in page
