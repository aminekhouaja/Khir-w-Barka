"""Tests du service de publication de paniers (BF-20, RG-1, RG-2, RG-3, RG-6)."""
from datetime import timedelta

import pytest

from app.services.erreurs import ErreurMetier
from app.services.paniers import publier_panier
from app.utils import maintenant


def _donnees(**modifs):
    debut = maintenant() + timedelta(hours=1)
    base = dict(titre="Panier", description="d", prix=4.0, valeur_estimee=12.0,
                quantite=3, debut_retrait=debut,
                fin_retrait=debut + timedelta(hours=2))
    base.update(modifs)
    return base


def test_publication_reussie(donnees):
    panier = publier_panier(donnees["commercant"], **_donnees())
    assert panier.id is not None
    assert panier.quantite_restante == 3
    assert panier.commerce is donnees["commerce"]  # RG-3
    assert panier.actif


def test_un_client_ne_peut_pas_publier(donnees):
    with pytest.raises(ErreurMetier):  # RG-2
        publier_panier(donnees["client"], **_donnees())


@pytest.mark.parametrize("modif", [
    {"prix": 12.0},               # RG-6 : prix égal à la valeur
    {"prix": 15.0},               # RG-6 : prix supérieur à la valeur
    {"prix": -1.0},
    {"quantite": 0},              # RG-1
    {"quantite": -2},
])
def test_valeurs_invalides_refusees(donnees, modif):
    with pytest.raises(ErreurMetier):
        publier_panier(donnees["commercant"], **_donnees(**modif))


def test_creneau_incoherent_refuse(donnees):
    debut = maintenant() + timedelta(hours=3)
    with pytest.raises(ErreurMetier):
        publier_panier(donnees["commercant"],
                       **_donnees(debut_retrait=debut,
                                  fin_retrait=debut - timedelta(hours=1)))


def test_creneau_deja_termine_refuse(donnees):
    debut = maintenant() - timedelta(hours=5)
    with pytest.raises(ErreurMetier):
        publier_panier(donnees["commercant"],
                       **_donnees(debut_retrait=debut,
                                  fin_retrait=debut + timedelta(hours=1)))
