"""Test de bout en bout : le parcours complet d'un panier, par les pages seules.

Deux navigateurs distincts (un commerçant, un client) utilisent l'application
comme de vrais utilisateurs, sans toucher directement à la base de données.
"""
from datetime import timedelta

import pytest

from app import create_app
from app.extensions import db
from app.models import Reservation
from app.utils import maintenant
from config import TestConfig


@pytest.fixture
def app():
    """Application SANS contexte permanent.

    Chaque requête a ainsi son propre contexte : deux navigateurs de test
    (commerçant et client) ne partagent pas l'utilisateur connecté, comme en
    conditions réelles.
    """
    application = create_app(TestConfig)
    with application.app_context():
        db.create_all()
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


def _nombre_reservations(app):
    with app.app_context():
        return Reservation.query.count()


def _code_de_la_reservation(app):
    with app.app_context():
        return Reservation.query.one().code_retrait


def _texte(reponse):
    return reponse.get_data(as_text=True).replace("&#39;", "'")


def test_parcours_complet(app):
    commercant = app.test_client()
    client = app.test_client()

    # 1. Le commerçant s'inscrit avec son commerce, puis publie un panier.
    rep = commercant.post("/auth/inscription", data={
        "role": "commercant", "nom": "Sami Ben Ahmed", "email": "sami@test.tn",
        "mot_de_passe": "test12345", "confirmation": "test12345",
        "nom_commerce": "Boulangerie Le Fournil", "type_commerce": "Boulangerie",
        "ville": "La Marsa", "adresse": "8 avenue Habib Bourguiba"})
    assert rep.status_code == 302
    debut = maintenant() + timedelta(hours=1)
    rep = commercant.post("/paniers/nouveau", data={
        "titre": "Panier du soir", "description": "Pain et viennoiseries",
        "prix": "4", "valeur_estimee": "12", "quantite": "1",
        "debut_retrait": debut.strftime("%Y-%m-%dT%H:%M"),
        "fin_retrait": (debut + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M")},
        follow_redirects=True)
    assert "Votre panier est publié" in _texte(rep)

    # 2. Un visiteur voit le panier sans compte et peut filtrer.
    visiteur = app.test_client()
    accueil = _texte(visiteur.get("/?ville=marsa&prix_max=5"))
    assert "Panier du soir" in accueil
    assert "Panier du soir" not in _texte(visiteur.get("/?ville=Sfax"))

    # 3. Le client s'inscrit, ouvre le panier et le réserve.
    client.post("/auth/inscription", data={
        "role": "client", "nom": "Amine", "email": "amine@test.tn",
        "mot_de_passe": "test12345", "confirmation": "test12345",
        "type_commerce": "Café"})
    panier_url = "/paniers/1"
    assert "Réserver ce panier" in _texte(client.get(panier_url))
    rep = client.post("/reservations/reserver/1", follow_redirects=True)
    assert "Panier réservé" in _texte(rep)
    code = _code_de_la_reservation(app)

    # 4. Le dernier exemplaire est pris : le panier disparaît de l'accueil.
    assert "Panier du soir" not in _texte(visiteur.get("/"))

    # 5. Le commerçant confirme le retrait avec le code.
    rep = commercant.post("/reservations/commerce", data={"code": code},
                          follow_redirects=True)
    assert "Retrait confirmé pour Amine" in _texte(rep)

    # 6. Le client note le commerce et l'ajoute à ses favoris.
    rep = client.post("/reservations/1/noter",
                      data={"note": "5", "commentaire": "Très frais"},
                      follow_redirects=True)
    assert "Merci pour votre avis" in _texte(rep)
    client.post("/favoris/1/ajouter")
    favoris = _texte(client.get("/favoris/"))
    assert "Boulangerie Le Fournil" in favoris

    # 7. La note est visible par tous sur la page du panier.
    detail = _texte(visiteur.get(panier_url))
    assert "5.0" in detail and "Très frais" in detail


def test_parcours_annulation_puis_nouvelle_reservation(app):
    commercant = app.test_client()
    client = app.test_client()
    commercant.post("/auth/inscription", data={
        "role": "commercant", "nom": "M", "email": "m@test.tn",
        "mot_de_passe": "test12345", "confirmation": "test12345",
        "nom_commerce": "Café Test", "type_commerce": "Café",
        "ville": "Tunis", "adresse": "1 rue Test"})
    debut = maintenant() + timedelta(hours=2)
    commercant.post("/paniers/nouveau", data={
        "titre": "Café du jour", "prix": "2", "valeur_estimee": "6",
        "quantite": "1", "debut_retrait": debut.strftime("%Y-%m-%dT%H:%M"),
        "fin_retrait": (debut + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M")})
    client.post("/auth/inscription", data={
        "role": "client", "nom": "C", "email": "c@test.tn",
        "mot_de_passe": "test12345", "confirmation": "test12345",
        "type_commerce": "Café"})

    client.post("/reservations/reserver/1")
    rep = client.post("/reservations/1/annuler", follow_redirects=True)
    assert "Réservation annulée" in _texte(rep)
    # Le panier est de nouveau disponible, et le client peut le reprendre.
    assert "Café du jour" in _texte(app.test_client().get("/"))
    rep = client.post("/reservations/reserver/1", follow_redirects=True)
    assert "Panier réservé" in _texte(rep)
    assert _nombre_reservations(app) == 2
