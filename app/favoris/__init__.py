"""Blueprint « favoris » : commerces suivis par un client."""
from flask import Blueprint

bp = Blueprint("favoris", __name__)

from app.favoris import routes  # noqa: E402,F401
