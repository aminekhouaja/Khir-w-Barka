"""Tests des modèles : héritage, règles de gestion RG-1 et RG-6, relations."""
from datetime import timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import (Avis, Client, Commercant, Favori, Reservation,
                        StatutReservation, Utilisateur)
from app.utils import generer_code_retrait, maintenant


def test_heritage_table_unique(donnees):
    """Client et Commerçant sont dans la même table, distingués par « role »."""
    roles = {u.email: u.role for u in Utilisateur.query.all()}
    assert roles == {"c@test.tn": "client", "m@test.tn": "commercant"}
    assert isinstance(Utilisateur.query.filter_by(email="c@test.tn").one(), Client)
    assert isinstance(Utilisateur.query.filter_by(email="m@test.tn").one(),
                      Commercant)


def test_mot_de_passe_jamais_en_clair(donnees):
    """BNF-02 : le mot de passe est haché et vérifiable."""
    client = donnees["client"]
    assert "secret123" not in client.mot_de_passe_hash
    assert client.verifier_mot_de_passe("secret123")
    assert not client.verifier_mot_de_passe("mauvais")


def test_email_unique(donnees):
    """Deux utilisateurs ne peuvent pas avoir le même e-mail."""
    doublon = Client(nom="Autre", email="c@test.tn", mot_de_passe_hash="x")
    db.session.add(doublon)
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_quantite_negative_refusee(donnees):
    """RG-1 : la quantité restante ne peut pas être négative."""
    donnees["panier"].quantite_restante = -1
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_prix_superieur_valeur_refuse(donnees):
    """RG-6 : le prix doit être strictement inférieur à la valeur estimée."""
    donnees["panier"].prix = 12.0
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_panier_disponible(donnees):
    """Un panier actif, en stock et dans son créneau est disponible."""
    panier = donnees["panier"]
    assert panier.est_disponible()
    panier.quantite_restante = 0
    assert not panier.est_disponible()
    panier.quantite_restante = 1
    panier.actif = False
    assert not panier.est_disponible()
    panier.actif = True
    assert not panier.est_disponible(panier.fin_retrait + timedelta(minutes=1))


def test_reservation_valeurs_par_defaut(donnees):
    """Une nouvelle réservation est « Réservée », non payée, avec un code."""
    reservation = Reservation(panier=donnees["panier"], client=donnees["client"])
    db.session.add(reservation)
    db.session.commit()
    assert reservation.statut == StatutReservation.RESERVEE
    assert reservation.paye is False
    assert len(reservation.code_retrait) == 6
    assert reservation in donnees["client"].reservations


def test_avis_note_entre_1_et_5(donnees):
    """La note d'un avis doit être comprise entre 1 et 5."""
    reservation = Reservation(panier=donnees["panier"], client=donnees["client"])
    db.session.add(reservation)
    db.session.commit()
    db.session.add(Avis(note=6, reservation=reservation))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_favori_unique(donnees):
    """Un client ne peut pas ajouter deux fois le même commerce en favori."""
    db.session.add(Favori(client=donnees["client"], commerce=donnees["commerce"]))
    db.session.commit()
    db.session.add(Favori(client=donnees["client"], commerce=donnees["commerce"]))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_code_retrait_sans_caracteres_ambigus():
    """Le code de retrait évite les caractères 0, O, 1 et I."""
    for _ in range(200):
        code = generer_code_retrait()
        assert len(code) == 6
        assert not set(code) & set("01OI")


def test_commerce_rattache_au_commercant(donnees):
    """Un commerçant possède ses commerces, un commerce ses paniers."""
    commercant = donnees["commercant"]
    assert donnees["commerce"] in commercant.commerces
    assert donnees["panier"] in donnees["commerce"].paniers
    assert maintenant() < donnees["panier"].fin_retrait
