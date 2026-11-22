"""Décorateurs de contrôle d'accès (BNF-03)."""
from functools import wraps

from flask import abort
from flask_login import current_user, login_required


def role_requis(role):
    """Exige un utilisateur connecté ayant le rôle donné, sinon erreur 403.

    Un visiteur non connecté est d'abord redirigé vers la page de connexion.
    """

    def decorateur(vue):
        @wraps(vue)
        @login_required
        def vue_protegee(*args, **kwargs):
            if current_user.role != role:
                abort(403)
            return vue(*args, **kwargs)

        return vue_protegee

    return decorateur
