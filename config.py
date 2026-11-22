"""Configuration de l'application TGTG Tunisie.

Trois configurations : développement (par défaut), test et production.
Les valeurs sensibles sont lues dans les variables d'environnement.
"""
import os


class Config:
    """Configuration de base (développement)."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "cle-de-developpement-a-changer")
    # Chemin relatif : le fichier est créé dans le dossier « instance/ ».
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///tgtg.db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False


class TestConfig(Config):
    """Configuration des tests : base en mémoire, CSRF désactivé."""

    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    SECRET_KEY = "cle-de-test"


class ProductionConfig(Config):
    """Configuration de production : la clé secrète est obligatoire."""

    SECRET_KEY = os.environ.get("SECRET_KEY")
