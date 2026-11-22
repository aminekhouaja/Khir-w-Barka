"""Blueprint « auth » (à compléter aux sprints suivants)."""
from flask import Blueprint

bp = Blueprint("auth", __name__)

from app.auth import routes  # noqa: E402,F401
