"""Tests des commandes en ligne de commande (init-db, seed)."""
from app.models import Client, Commercant, Panier


def test_init_db(app):
    resultat = app.test_cli_runner().invoke(args=["init-db"])
    assert resultat.exit_code == 0
    assert "initialisée" in resultat.output


def test_seed_cree_les_donnees_de_demo(app):
    runner = app.test_cli_runner()
    resultat = runner.invoke(args=["seed"])
    assert resultat.exit_code == 0
    assert Client.query.count() == 1
    assert Commercant.query.count() == 2
    assert Panier.query.count() == 2


def test_seed_ne_duplique_pas(app):
    runner = app.test_cli_runner()
    runner.invoke(args=["seed"])
    resultat = runner.invoke(args=["seed"])
    assert "existent déjà" in resultat.output
    assert Panier.query.count() == 2
