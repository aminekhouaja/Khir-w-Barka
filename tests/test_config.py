"""Tests de la configuration de production (déploiement, BNF-02, BNF-04)."""
import importlib

import pytest

import config as module_config


def _recharger_config(monkeypatch, **variables):
    """Recharge config.py avec des variables d'environnement données."""
    for nom in ("SECRET_KEY", "COOKIE_SECURE"):
        monkeypatch.delenv(nom, raising=False)
    for nom, valeur in variables.items():
        monkeypatch.setenv(nom, valeur)
    return importlib.reload(module_config)


@pytest.fixture(autouse=True)
def _restaurer_config():
    yield
    importlib.reload(module_config)


def test_production_sans_cle_secrete_refuse_de_demarrer(monkeypatch):
    cfg = _recharger_config(monkeypatch)
    from app import create_app
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app(cfg.ProductionConfig)


def test_production_avec_cle_secrete(monkeypatch):
    cfg = _recharger_config(monkeypatch, SECRET_KEY="une-cle-de-test")
    from app import create_app
    app = create_app(cfg.ProductionConfig)
    assert app.config["SECRET_KEY"] == "une-cle-de-test"
    assert app.config["SESSION_COOKIE_SECURE"] is True
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"
    assert not app.debug


def test_cookie_secure_desactivable_si_site_en_http(monkeypatch):
    cfg = _recharger_config(monkeypatch, SECRET_KEY="k", COOKIE_SECURE="0")
    from app import create_app
    assert create_app(cfg.ProductionConfig).config["SESSION_COOKIE_SECURE"] is False


def test_fichier_wsgi_modele_est_valide(monkeypatch, tmp_path):
    """Le modèle PythonAnywhere démarre une application fonctionnelle."""
    import pathlib
    import runpy
    import sys
    # Sur PythonAnywhere le processus est neuf : config n'est pas encore importé.
    monkeypatch.delitem(sys.modules, "config", raising=False)
    racine = pathlib.Path(__file__).resolve().parent.parent
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'wsgi.db'}")
    monkeypatch.setenv("COOKIE_SECURE", "0")
    contenu = (racine / "wsgi_pythonanywhere.py").read_text(encoding="utf-8")
    contenu = contenu.replace("/home/VOTRE_NOM/tgtg-tunisie", str(racine))
    modele = tmp_path / "wsgi.py"
    modele.write_text(contenu, encoding="utf-8")
    espace = runpy.run_path(str(modele))
    application = espace["application"]
    with application.app_context():
        from app.extensions import db
        db.create_all()
        reponse = application.test_client().get("/")
        assert reponse.status_code == 200
        db.session.remove()
        db.engine.dispose()
