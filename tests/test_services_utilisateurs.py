"""Tests du service des comptes (BF-03, BF-04, BNF-02)."""
import pytest

from app.models import Client, Commercant, Utilisateur
from app.services.erreurs import ErreurMetier
from app.services.utilisateurs import authentifier, inscrire_utilisateur

COMMERCE = {"nom": "Café Test", "type_commerce": "Café", "ville": "Sfax",
            "adresse": "1 rue Test"}


def test_inscription_client(app):
    u = inscrire_utilisateur("client", "Ali", "Ali@Test.tn", "motdepasse1")
    assert isinstance(u, Client)
    assert u.email == "ali@test.tn"  # e-mail normalisé en minuscules


def test_inscription_commercant_cree_son_commerce(app):
    u = inscrire_utilisateur("commercant", "Sami", "s@test.tn", "motdepasse1",
                             commerce=COMMERCE)
    assert isinstance(u, Commercant)
    assert len(u.commerces) == 1
    assert u.commerces[0].ville == "Sfax"


def test_commercant_sans_commerce_refuse(app):
    with pytest.raises(ErreurMetier):
        inscrire_utilisateur("commercant", "Sami", "s@test.tn", "motdepasse1")


def test_email_deja_utilise_refuse(app):
    inscrire_utilisateur("client", "Ali", "a@test.tn", "motdepasse1")
    with pytest.raises(ErreurMetier):
        inscrire_utilisateur("client", "Autre", "A@test.tn", "motdepasse2")


def test_role_inconnu_refuse(app):
    with pytest.raises(ErreurMetier):
        inscrire_utilisateur("admin", "X", "x@test.tn", "motdepasse1")


def test_mot_de_passe_jamais_en_clair(app):
    u = inscrire_utilisateur("client", "Ali", "a@test.tn", "motdepasse1")
    assert "motdepasse1" not in u.mot_de_passe_hash
    assert Utilisateur.query.count() == 1


def test_authentification(app):
    inscrire_utilisateur("client", "Ali", "a@test.tn", "motdepasse1")
    assert authentifier("A@test.tn", "motdepasse1") is not None
    assert authentifier("a@test.tn", "faux") is None
    assert authentifier("inconnu@test.tn", "motdepasse1") is None
