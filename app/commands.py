"""Commandes en ligne de commande : initialiser la base et créer des données de démo.

Utilisation :
    flask --app run init-db
    flask --app run seed
"""
from datetime import timedelta

import click

from app.extensions import db
from app.models import Client, Commerce, Commercant, Panier
from app.utils import maintenant


def enregistrer_commandes(app):
    """Enregistre les commandes personnalisées sur l'application."""

    @app.cli.command("init-db")
    def init_db():
        """Crée les tables de la base de données."""
        db.create_all()
        click.echo("Base de données initialisée.")

    @app.cli.command("seed")
    def seed():
        """Remplit la base avec des données de démonstration."""
        db.create_all()
        if Client.query.first():
            click.echo("Des données existent déjà : rien n'a été ajouté.")
            return

        client = Client(nom="Amine Test", email="client@demo.tn",
                        telephone="20123456")
        client.definir_mot_de_passe("demo1234")

        boulanger = Commercant(nom="Karim Ben Salah", email="boulangerie@demo.tn",
                               telephone="71234567")
        boulanger.definir_mot_de_passe("demo1234")
        patissier = Commercant(nom="Sonia Trabelsi", email="patisserie@demo.tn",
                               telephone="72345678")
        patissier.definir_mot_de_passe("demo1234")

        boulangerie = Commerce(nom="Boulangerie El Medina",
                               type_commerce="Boulangerie", ville="Tunis",
                               adresse="12 rue de la Kasbah",
                               commercant=boulanger)
        patisserie = Commerce(nom="Pâtisserie Les Délices",
                              type_commerce="Pâtisserie", ville="Sousse",
                              adresse="5 avenue Habib Bourguiba",
                              commercant=patissier)

        debut = maintenant().replace(hour=19, minute=0, second=0, microsecond=0)
        if debut < maintenant():
            debut += timedelta(days=1)
        fin = debut + timedelta(hours=2)

        paniers = [
            Panier(titre="Panier pain et viennoiseries",
                   description="Assortiment du jour : baguettes, croissants.",
                   prix=4.0, valeur_estimee=12.0, quantite_restante=5,
                   debut_retrait=debut, fin_retrait=fin, commerce=boulangerie),
            Panier(titre="Panier pâtisseries orientales",
                   description="Makrouts, baklawa et gâteaux du jour.",
                   prix=6.0, valeur_estimee=18.0, quantite_restante=3,
                   debut_retrait=debut, fin_retrait=fin, commerce=patisserie),
        ]

        db.session.add_all([client, boulanger, patissier, boulangerie,
                            patisserie, *paniers])
        db.session.commit()
        click.echo("Données de démonstration ajoutées "
                   "(mot de passe de tous les comptes : demo1234).")
