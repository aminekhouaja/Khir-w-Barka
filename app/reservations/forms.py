"""Formulaire de confirmation du retrait."""
from flask_wtf import FlaskForm
from wtforms import IntegerField, StringField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange, Optional


class RetraitForm(FlaskForm):
    """Saisie du code de retrait présenté par le client (BF-23)."""

    code = StringField("Code de retrait",
                       validators=[DataRequired(), Length(max=10)])
    submit = SubmitField("Confirmer le retrait")


class AvisForm(FlaskForm):
    """Note d'un commerce après le retrait (BF-14)."""

    note = IntegerField("Note", validators=[DataRequired(),
                                            NumberRange(min=1, max=5)])
    commentaire = StringField("Commentaire", validators=[Optional(),
                                                         Length(max=500)])
