"""Tests du service des avis (BF-14)."""
import pytest

from app.extensions import db
from app.models import Avis, Client
from app.services.avis import (avis_recents, noter_reservation,
                               statistiques_commerces)
from app.services.erreurs import ErreurAcces, ErreurMetier
from app.services.reservations import confirmer_retrait, reserver_panier


def _reservation_retiree(donnees, client=None):
    client = client or donnees["client"]
    res = reserver_panier(client, donnees["panier"].id)
    confirmer_retrait(donnees["commercant"], res.code_retrait)
    return res


def _autre_client(email="c2@test.tn"):
    c = Client(nom="Autre Client", email=email)
    c.definir_mot_de_passe("secret123")
    db.session.add(c)
    db.session.commit()
    return c


def test_notation_apres_retrait(donnees):
    res = _reservation_retiree(donnees)
    avis = noter_reservation(donnees["client"], res.id, 4, "  Très bon  ")
    assert avis.note == 4
    assert avis.commentaire == "Très bon"


def test_commentaire_vide_devient_none(donnees):
    res = _reservation_retiree(donnees)
    assert noter_reservation(donnees["client"], res.id, 5, "   ").commentaire is None


def test_notation_avant_retrait_refusee(donnees):
    res = reserver_panier(donnees["client"], donnees["panier"].id)
    with pytest.raises(ErreurMetier):
        noter_reservation(donnees["client"], res.id, 5)


def test_un_seul_avis_par_reservation(donnees):
    res = _reservation_retiree(donnees)
    noter_reservation(donnees["client"], res.id, 5)
    with pytest.raises(ErreurMetier):
        noter_reservation(donnees["client"], res.id, 1)
    assert Avis.query.count() == 1


@pytest.mark.parametrize("note", [0, 6, -1, "5", None])
def test_note_hors_limites_refusee(donnees, note):
    res = _reservation_retiree(donnees)
    with pytest.raises(ErreurMetier):
        noter_reservation(donnees["client"], res.id, note)


def test_noter_la_reservation_d_un_autre_refuse(donnees):
    res = _reservation_retiree(donnees)
    with pytest.raises(ErreurAcces):
        noter_reservation(_autre_client(), res.id, 5)
    with pytest.raises(ErreurAcces):
        noter_reservation(donnees["client"], 9999, 5)


def test_statistiques_et_avis_recents(donnees):
    assert statistiques_commerces([donnees["commerce"].id]) == {}
    assert statistiques_commerces([]) == {}
    r1 = _reservation_retiree(donnees)
    r2 = _reservation_retiree(donnees, _autre_client())
    noter_reservation(donnees["client"], r1.id, 5, "Super")
    noter_reservation(r2.client, r2.id, 4)
    stats = statistiques_commerces([donnees["commerce"].id])
    assert stats[donnees["commerce"].id] == (4.5, 2)
    recents = avis_recents(donnees["commerce"].id)
    assert [a.commentaire for a in recents] == ["Super"]
