"""Blueprint « paniers » (à compléter aux sprints suivants)."""
from flask import Blueprint

bp = Blueprint("paniers", __name__)

from app.paniers import routes  # noqa: E402,F401
