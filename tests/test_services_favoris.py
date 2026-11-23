"""Tests du service des favoris (BF-15)."""
import pytest

from app.models import Favori
from app.services.erreurs import ErreurMetier
from app.services.favoris import (ajouter_favori, est_favori,
                                  favoris_du_client, retirer_favori)


def test_ajout_et_liste(donnees):
    client, commerce = donnees["client"], donnees["commerce"]
    assert not est_favori(client, commerce.id)
    ajouter_favori(client, commerce.id)
    assert est_favori(client, commerce.id)
    assert favoris_du_client(client) == [commerce]


def test_ajout_deux_fois_sans_doublon(donnees):
    ajouter_favori(donnees["client"], donnees["commerce"].id)
    ajouter_favori(donnees["client"], donnees["commerce"].id)
    assert Favori.query.count() == 1


def test_retrait(donnees):
    ajouter_favori(donnees["client"], donnees["commerce"].id)
    retirer_favori(donnees["client"], donnees["commerce"].id)
    assert favoris_du_client(donnees["client"]) == []
    retirer_favori(donnees["client"], donnees["commerce"].id)  # sans effet


def test_commercant_refuse(donnees):
    with pytest.raises(ErreurMetier):
        ajouter_favori(donnees["commercant"], donnees["commerce"].id)


def test_commerce_inexistant(donnees):
    with pytest.raises(ErreurMetier):
        ajouter_favori(donnees["client"], 9999)
    with pytest.raises(ErreurMetier):
        retirer_favori(donnees["client"], 9999)
