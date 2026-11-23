"""Formulaire de confirmation du retrait."""
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField
from wtforms.validators import DataRequired, Length


class RetraitForm(FlaskForm):
    """Saisie du code de retrait présenté par le client (BF-23)."""

    code = StringField("Code de retrait",
                       validators=[DataRequired(), Length(max=10)])
    submit = SubmitField("Confirmer le retrait")
