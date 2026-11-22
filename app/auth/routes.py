"""Routes d'authentification : inscription, connexion, déconnexion (sprint 1)."""
from urllib.parse import urljoin, urlparse

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user

from app.auth import bp
from app.auth.forms import ConnexionForm, InscriptionForm
from app.services.erreurs import ErreurMetier
from app.services.utilisateurs import authentifier, inscrire_utilisateur


def _destination_sure(cible):
    """Vrai si ``cible`` est une adresse interne au site (anti redirection ouverte)."""
    if not cible:
        return False
    base = urlparse(request.host_url)
    lien = urlparse(urljoin(request.host_url, cible))
    return lien.scheme in ("http", "https") and lien.netloc == base.netloc


def _accueil_selon_role():
    """Page d'arrivée après connexion : l'espace du commerçant ou l'accueil."""
    if current_user.role == "commercant":
        return url_for("paniers.mes_paniers")
    return url_for("main.accueil")


@bp.route("/inscription", methods=["GET", "POST"])
def inscription():
    """Crée un compte client ou commerçant (BF-03)."""
    if current_user.is_authenticated:
        return redirect(_accueil_selon_role())
    form = InscriptionForm()
    if form.validate_on_submit():
        commerce = None
        if form.role.data == "commercant":
            commerce = {
                "nom": form.nom_commerce.data.strip(),
                "type_commerce": form.type_commerce.data,
                "ville": form.ville.data.strip(),
                "adresse": form.adresse.data.strip(),
            }
        try:
            utilisateur = inscrire_utilisateur(
                role=form.role.data,
                nom=form.nom.data,
                email=form.email.data,
                mot_de_passe=form.mot_de_passe.data,
                telephone=form.telephone.data or None,
                commerce=commerce,
            )
        except ErreurMetier as erreur:
            flash(str(erreur), "danger")
        else:
            login_user(utilisateur)
            flash("Votre compte a été créé. Bienvenue !", "success")
            return redirect(_accueil_selon_role())
    return render_template("auth/inscription.html", form=form)


@bp.route("/connexion", methods=["GET", "POST"])
def connexion():
    """Connecte un utilisateur (BF-04)."""
    if current_user.is_authenticated:
        return redirect(_accueil_selon_role())
    form = ConnexionForm()
    if form.validate_on_submit():
        utilisateur = authentifier(form.email.data, form.mot_de_passe.data)
        if utilisateur is None:
            flash("E-mail ou mot de passe incorrect.", "danger")
        else:
            login_user(utilisateur)
            cible = request.args.get("next")
            if _destination_sure(cible):
                return redirect(cible)
            return redirect(_accueil_selon_role())
    return render_template("auth/connexion.html", form=form)


@bp.route("/deconnexion", methods=["POST"])
def deconnexion():
    """Déconnecte l'utilisateur (méthode POST protégée par CSRF)."""
    logout_user()
    flash("Vous êtes déconnecté.", "info")
    return redirect(url_for("main.accueil"))
