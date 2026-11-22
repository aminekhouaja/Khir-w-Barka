"""Fixtures partagées : application de test et base en mémoire."""
from datetime import timedelta

import pytest

from app import create_app
from app.extensions import db
from app.models import Client, Commerce, Commercant, Panier
from app.utils import maintenant
from config import TestConfig


@pytest.fixture
def app():
    """Application configurée pour les tests, avec une base vide en mémoire."""
    application = create_app(TestConfig)
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture
def client_http(app):
    """Client HTTP de test Flask."""
    return app.test_client()


@pytest.fixture
def donnees(app):
    """Un client, un commerçant, un commerce et un panier disponible."""
    client = Client(nom="Client Test", email="c@test.tn")
    client.definir_mot_de_passe("secret123")
    commercant = Commercant(nom="Commerçant Test", email="m@test.tn")
    commercant.definir_mot_de_passe("secret123")
    commerce = Commerce(nom="Boulangerie Test", type_commerce="Boulangerie",
                        ville="Tunis", commercant=commercant)
    panier = Panier(titre="Panier test", prix=4.0, valeur_estimee=12.0,
                    quantite_restante=2,
                    debut_retrait=maintenant() + timedelta(hours=1),
                    fin_retrait=maintenant() + timedelta(hours=3),
                    commerce=commerce)
    db.session.add_all([client, commercant, commerce, panier])
    db.session.commit()
    return {"client": client, "commercant": commercant,
            "commerce": commerce, "panier": panier}
