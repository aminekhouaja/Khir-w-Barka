"""Logique métier des comptes : inscription et authentification (BF-03, BF-04)."""
from app.extensions import db
from app.models import Client, Commerce, Commercant, Utilisateur
from app.services.erreurs import ErreurMetier


def inscrire_utilisateur(role, nom, email, mot_de_passe, telephone=None,
                         commerce=None):
    """Crée un compte client ou commerçant et le retourne.

    Pour un commerçant, ``commerce`` est un dictionnaire (nom, type_commerce,
    ville, adresse) : le commerce est créé en même temps que le compte (D-013).
    Lève ErreurMetier si l'e-mail est déjà utilisé ou si les données sont
    incohérentes.
    """
    email = email.strip().lower()
    if Utilisateur.query.filter_by(email=email).first():
        raise ErreurMetier("Cette adresse e-mail est déjà utilisée.")

    if role == "client":
        utilisateur = Client(nom=nom.strip(), email=email, telephone=telephone)
    elif role == "commercant":
        if not commerce:
            raise ErreurMetier("Un commerçant doit renseigner son commerce.")
        utilisateur = Commercant(nom=nom.strip(), email=email,
                                 telephone=telephone)
        utilisateur.commerces.append(Commerce(**commerce))
    else:
        raise ErreurMetier("Rôle inconnu.")

    utilisateur.definir_mot_de_passe(mot_de_passe)
    db.session.add(utilisateur)
    db.session.commit()
    return utilisateur


def authentifier(email, mot_de_passe):
    """Retourne l'utilisateur si les identifiants sont corrects, sinon None.

    Le même résultat est renvoyé pour un e-mail inconnu et un mauvais mot de
    passe, afin de ne pas révéler quels comptes existent.
    """
    utilisateur = Utilisateur.query.filter_by(
        email=email.strip().lower()
    ).first()
    if utilisateur and utilisateur.verifier_mot_de_passe(mot_de_passe):
        return utilisateur
    return None
