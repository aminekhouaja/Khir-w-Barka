"""Modèle du fichier WSGI pour PythonAnywhere.

Ne s'exécute pas ici : copier tout ce contenu dans le fichier WSGI de l'onglet
« Web » de PythonAnywhere (remplacer son contenu), puis adapter les 2 valeurs
marquées « À ADAPTER ». Voir DEPLOIEMENT.md.
"""
import os
import sys

# À ADAPTER : remplacer VOTRE_NOM par votre nom d'utilisateur PythonAnywhere.
CHEMIN_PROJET = "/home/VOTRE_NOM/tgtg-tunisie"
if CHEMIN_PROJET not in sys.path:
    sys.path.insert(0, CHEMIN_PROJET)

# À ADAPTER : clé secrète générée avec
#   python -c "import secrets; print(secrets.token_hex(32))"
# Ne jamais la publier sur GitHub : ce fichier-ci garde une valeur factice,
# la vraie clé se met uniquement dans le fichier WSGI sur PythonAnywhere.
os.environ["SECRET_KEY"] = "REMPLACER-PAR-UNE-CLE-LONGUE-ET-ALEATOIRE"

from app import create_app  # noqa: E402
from config import ProductionConfig  # noqa: E402

application = create_app(ProductionConfig)
