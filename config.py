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
    """Configuration de production (hébergement en ligne).

    - La clé secrète est obligatoire (variable d'environnement SECRET_KEY) ;
      l'application refuse de démarrer sans elle.
    - Les cookies de session ne sont envoyés qu'en HTTPS (BNF-04). Si le site
      est servi en HTTP, définir COOKIE_SECURE=0 sinon la connexion échoue.
    """

    SECRET_KEY = os.environ.get("SECRET_KEY")
    SESSION_COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "1") != "0"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
