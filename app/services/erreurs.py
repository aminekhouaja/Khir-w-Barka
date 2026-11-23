"""Erreur levée par les services quand une règle de gestion n'est pas respectée."""


class ErreurMetier(Exception):
    """Violation d'une règle de gestion (le message est affiché à l'utilisateur)."""


class ErreurAcces(Exception):
    """L'utilisateur tente d'agir sur une ressource qui ne lui appartient pas."""
