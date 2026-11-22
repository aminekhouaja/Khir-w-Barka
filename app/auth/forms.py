"""Formulaires d'inscription et de connexion."""
import re

from flask_wtf import FlaskForm
from wtforms import PasswordField, SelectField, StringField, SubmitField
from wtforms.validators import (DataRequired, EqualTo, Length, Optional,
                                Regexp, ValidationError)

TYPES_COMMERCE = ["Boulangerie", "Pâtisserie", "Restaurant", "Café", "Autre"]
EMAIL_REGEX = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class InscriptionForm(FlaskForm):
    """Inscription d'un client ou d'un commerçant (BF-03)."""

    role = SelectField(
        "Je suis", choices=[("client", "Client"), ("commercant", "Commerçant")]
    )
    nom = StringField("Nom complet", validators=[DataRequired(), Length(max=100)])
    email = StringField(
        "Adresse e-mail",
        validators=[DataRequired(), Length(max=120),
                    Regexp(EMAIL_REGEX, message="Adresse e-mail invalide.")],
    )
    telephone = StringField(
        "Téléphone", validators=[Optional(), Length(max=20)]
    )
    mot_de_passe = PasswordField(
        "Mot de passe",
        validators=[DataRequired(),
                    Length(min=8, message="Au moins 8 caractères.")],
    )
    confirmation = PasswordField(
        "Confirmer le mot de passe",
        validators=[EqualTo("mot_de_passe",
                            message="Les mots de passe diffèrent.")],
    )
    # Champs du commerce : obligatoires seulement pour un commerçant.
    nom_commerce = StringField("Nom du commerce", validators=[Length(max=100)])
    type_commerce = SelectField(
        "Type de commerce", choices=[(t, t) for t in TYPES_COMMERCE]
    )
    ville = StringField("Ville", validators=[Length(max=60)])
    adresse = StringField("Adresse", validators=[Length(max=200)])
    submit = SubmitField("Créer mon compte")

    def validate_telephone(self, champ):
        """Accepte uniquement chiffres, espaces, + et tirets."""
        if champ.data and not re.fullmatch(r"[0-9 +\-]{8,20}", champ.data):
            raise ValidationError("Numéro de téléphone invalide.")

    def _exiger_pour_commercant(self, champ):
        if self.role.data == "commercant" and not (champ.data or "").strip():
            raise ValidationError("Champ obligatoire pour un commerçant.")

    def validate_nom_commerce(self, champ):
        """Le nom du commerce est requis pour un commerçant."""
        self._exiger_pour_commercant(champ)

    def validate_ville(self, champ):
        """La ville est requise pour un commerçant."""
        self._exiger_pour_commercant(champ)

    def validate_adresse(self, champ):
        """L'adresse est requise pour un commerçant."""
        self._exiger_pour_commercant(champ)


class ConnexionForm(FlaskForm):
    """Connexion (BF-04)."""

    email = StringField("Adresse e-mail", validators=[DataRequired()])
    mot_de_passe = PasswordField("Mot de passe", validators=[DataRequired()])
    submit = SubmitField("Se connecter")
