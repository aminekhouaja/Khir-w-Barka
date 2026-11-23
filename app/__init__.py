"""Fabrique de l'application Flask (patron « application factory »)."""
from flask import Flask, render_template

from config import Config
from app.extensions import csrf, db, login_manager


def create_app(config_class=Config):
    """Crée et configure l'application.

    Le paramètre permet d'utiliser une autre configuration (ex. pour les tests).
    """
    app = Flask(__name__)
    app.config.from_object(config_class)
    if not app.config.get("SECRET_KEY"):
        raise RuntimeError(
            "SECRET_KEY manquante : définissez la variable d'environnement "
            "SECRET_KEY avant de lancer l'application."
        )

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Les modèles doivent être importés pour que les tables soient connues.
    from app import models  # noqa: F401

    from app.main import bp as main_bp
    from app.auth import bp as auth_bp
    from app.paniers import bp as paniers_bp
    from app.reservations import bp as reservations_bp
    from app.favoris import bp as favoris_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(paniers_bp, url_prefix="/paniers")
    app.register_blueprint(reservations_bp, url_prefix="/reservations")
    app.register_blueprint(favoris_bp, url_prefix="/favoris")

    @app.errorhandler(403)
    def acces_refuse(_erreur):
        return render_template("erreurs/403.html"), 403

    @app.errorhandler(404)
    def page_introuvable(_erreur):
        return render_template("erreurs/404.html"), 404

    from app.commands import enregistrer_commandes
    enregistrer_commandes(app)

    return app
