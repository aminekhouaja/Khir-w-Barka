"""Tests du service de réservation (BF-11, BF-13, BF-23, RG-1 à RG-5, BNF-08)."""
import threading
from datetime import timedelta

import pytest

from app import create_app
from app.extensions import db
from app.models import (Client, Commerce, Commercant, Panier, Reservation,
                        StatutReservation)
from app.services.erreurs import ErreurAcces, ErreurMetier
from app.services.reservations import (annuler_reservation, confirmer_retrait,
                                       reserver_panier,
                                       reservations_du_client,
                                       reservations_du_commercant)
from app.utils import maintenant
from config import TestConfig


def _autre_client(email="c2@test.tn"):
    client = Client(nom="Autre Client", email=email)
    client.definir_mot_de_passe("secret123")
    db.session.add(client)
    db.session.commit()
    return client


# ---------------------------------------------------------------- réserver
def test_reservation_diminue_le_stock(donnees):
    res = reserver_panier(donnees["client"], donnees["panier"].id)
    assert res.statut == StatutReservation.RESERVEE
    assert len(res.code_retrait) == 6
    assert db.session.get(Panier, donnees["panier"].id).quantite_restante == 1


def test_dernier_exemplaire_puis_epuise(donnees):
    donnees["panier"].quantite_restante = 1
    db.session.commit()
    reserver_panier(donnees["client"], donnees["panier"].id)
    with pytest.raises(ErreurMetier):  # RG-1 : jamais de stock négatif
        reserver_panier(_autre_client(), donnees["panier"].id)
    assert db.session.get(Panier, donnees["panier"].id).quantite_restante == 0


def test_un_commercant_ne_peut_pas_reserver(donnees):
    with pytest.raises(ErreurMetier):  # RG-2
        reserver_panier(donnees["commercant"], donnees["panier"].id)


def test_pas_de_doublon(donnees):  # RG-4
    reserver_panier(donnees["client"], donnees["panier"].id)
    with pytest.raises(ErreurMetier):
        reserver_panier(donnees["client"], donnees["panier"].id)
    assert db.session.get(Panier, donnees["panier"].id).quantite_restante == 1


def test_panier_inexistant(donnees):
    with pytest.raises(ErreurMetier):
        reserver_panier(donnees["client"], 9999)


def test_panier_desactive_ou_termine_refuse(donnees):
    panier = donnees["panier"]
    panier.actif = False
    db.session.commit()
    with pytest.raises(ErreurMetier):
        reserver_panier(donnees["client"], panier.id)
    panier.actif = True
    panier.fin_retrait = maintenant() - timedelta(minutes=1)
    db.session.commit()
    with pytest.raises(ErreurMetier):
        reserver_panier(donnees["client"], panier.id)


def test_deux_clients_reservent_le_meme_panier(donnees):
    reserver_panier(donnees["client"], donnees["panier"].id)
    reserver_panier(_autre_client(), donnees["panier"].id)
    assert db.session.get(Panier, donnees["panier"].id).quantite_restante == 0


def test_concurrence_dernier_exemplaire(tmp_path):
    """BNF-08 : 8 clients réservent en même temps le dernier exemplaire."""
    class ConfigFichier(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'concurrence.db'}"

    app = create_app(ConfigFichier)
    with app.app_context():
        db.create_all()
        marchand = Commercant(nom="M", email="m@t.tn")
        marchand.definir_mot_de_passe("secret123")
        commerce = Commerce(nom="C", type_commerce="Café", ville="Tunis",
                            commercant=marchand)
        panier = Panier(titre="Dernier", prix=1.0, valeur_estimee=3.0,
                        quantite_restante=1, commerce=commerce,
                        debut_retrait=maintenant() + timedelta(hours=1),
                        fin_retrait=maintenant() + timedelta(hours=2))
        clients = []
        for i in range(8):
            c = Client(nom=f"C{i}", email=f"c{i}@t.tn")
            c.definir_mot_de_passe("secret123")
            clients.append(c)
        db.session.add_all([marchand, commerce, panier, *clients])
        db.session.commit()
        panier_id = panier.id
        client_ids = [c.id for c in clients]
        db.session.remove()

    resultats = []

    def tenter(client_id):
        with app.app_context():
            client = db.session.get(Client, client_id)
            try:
                reserver_panier(client, panier_id)
                resultats.append("ok")
            except ErreurMetier:
                resultats.append("refus")
            finally:
                db.session.remove()

    fils = [threading.Thread(target=tenter, args=(i,)) for i in client_ids]
    for fil in fils:
        fil.start()
    for fil in fils:
        fil.join()

    with app.app_context():
        assert resultats.count("ok") == 1
        assert resultats.count("refus") == 7
        assert db.session.get(Panier, panier_id).quantite_restante == 0
        assert Reservation.query.count() == 1
        db.session.remove()
        db.engine.dispose()


# ----------------------------------------------------------------- annuler
def test_annulation_restitue_la_quantite(donnees):
    res = reserver_panier(donnees["client"], donnees["panier"].id)
    annuler_reservation(donnees["client"], res.id)
    assert res.statut == StatutReservation.ANNULEE
    assert db.session.get(Panier, donnees["panier"].id).quantite_restante == 2


def test_reserver_a_nouveau_apres_annulation(donnees):
    res = reserver_panier(donnees["client"], donnees["panier"].id)
    annuler_reservation(donnees["client"], res.id)
    nouvelle = reserver_panier(donnees["client"], donnees["panier"].id)
    assert nouvelle.id != res.id
    assert db.session.get(Panier, donnees["panier"].id).quantite_restante == 1


def test_annulation_apres_debut_du_creneau_refusee(donnees):  # RG-5
    res = reserver_panier(donnees["client"], donnees["panier"].id)
    donnees["panier"].debut_retrait = maintenant() - timedelta(minutes=5)
    db.session.commit()
    with pytest.raises(ErreurMetier):
        annuler_reservation(donnees["client"], res.id)
    assert res.statut == StatutReservation.RESERVEE


def test_annulation_deux_fois_refusee(donnees):
    res = reserver_panier(donnees["client"], donnees["panier"].id)
    annuler_reservation(donnees["client"], res.id)
    with pytest.raises(ErreurMetier):
        annuler_reservation(donnees["client"], res.id)
    assert db.session.get(Panier, donnees["panier"].id).quantite_restante == 2


def test_annuler_la_reservation_d_un_autre_refuse(donnees):
    res = reserver_panier(donnees["client"], donnees["panier"].id)
    with pytest.raises(ErreurAcces):
        annuler_reservation(_autre_client(), res.id)
    with pytest.raises(ErreurAcces):
        annuler_reservation(donnees["client"], 9999)


# ------------------------------------------------------------------ retrait
def test_confirmation_du_retrait(donnees):
    res = reserver_panier(donnees["client"], donnees["panier"].id)
    confirmee = confirmer_retrait(donnees["commercant"],
                                  f"  {res.code_retrait.lower()} ")
    assert confirmee.statut == StatutReservation.RETIREE
    assert confirmee.paye is True  # BF-30


def test_code_inconnu(donnees):
    with pytest.raises(ErreurMetier):
        confirmer_retrait(donnees["commercant"], "ZZZZZZ")
    with pytest.raises(ErreurMetier):
        confirmer_retrait(donnees["commercant"], "")


def test_confirmation_deux_fois_refusee(donnees):
    res = reserver_panier(donnees["client"], donnees["panier"].id)
    confirmer_retrait(donnees["commercant"], res.code_retrait)
    with pytest.raises(ErreurMetier):
        confirmer_retrait(donnees["commercant"], res.code_retrait)


def test_retrait_d_une_reservation_annulee_refuse(donnees):
    res = reserver_panier(donnees["client"], donnees["panier"].id)
    annuler_reservation(donnees["client"], res.id)
    with pytest.raises(ErreurMetier):
        confirmer_retrait(donnees["commercant"], res.code_retrait)


def test_un_autre_commercant_ne_peut_pas_confirmer(donnees):  # RG-3
    res = reserver_panier(donnees["client"], donnees["panier"].id)
    autre = Commercant(nom="Autre", email="autre@test.tn")
    autre.definir_mot_de_passe("secret123")
    db.session.add_all([autre, Commerce(nom="X", type_commerce="Café",
                                        ville="Sfax", commercant=autre)])
    db.session.commit()
    with pytest.raises(ErreurMetier):
        confirmer_retrait(autre, res.code_retrait)
    assert res.statut == StatutReservation.RESERVEE


def test_listes_de_reservations(donnees):
    res = reserver_panier(donnees["client"], donnees["panier"].id)
    assert reservations_du_client(donnees["client"]) == [res]
    assert reservations_du_commercant(donnees["commercant"]) == [res]
    assert reservations_du_client(_autre_client()) == []
