"""Fonctions utilitaires sans dépendance à Flask."""
import secrets
from datetime import datetime

# Alphabet sans caractères ambigus (pas de 0/O, 1/I) pour faciliter la saisie.
ALPHABET_CODE = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def generer_code_retrait(longueur=6):
    """Retourne un code de retrait aléatoire (ex. « K7M2QX »)."""
    return "".join(secrets.choice(ALPHABET_CODE) for _ in range(longueur))


def maintenant():
    """Retourne la date et l'heure locales (sans fuseau, comme SQLite)."""
    return datetime.now()
