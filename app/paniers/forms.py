"""Formulaire de publication d'un panier."""
from flask_wtf import FlaskForm
from wtforms import (DateTimeLocalField, FloatField, IntegerField, StringField,
                     SubmitField, TextAreaField)
from wtforms.validators import DataRequired, Length, NumberRange, Optional


class PanierForm(FlaskForm):
    """Publication d'un panier (BF-20)."""

    titre = StringField("Titre", validators=[DataRequired(), Length(max=100)])
    description = TextAreaField(
        "Description", validators=[Optional(), Length(max=1000)]
    )
    prix = FloatField(
        "Prix de vente (DT)", validators=[DataRequired(), NumberRange(min=0.1)]
    )
    valeur_estimee = FloatField(
        "Valeur estimée (DT)", validators=[DataRequired(), NumberRange(min=0.1)]
    )
    quantite = IntegerField(
        "Quantité disponible", validators=[DataRequired(), NumberRange(min=1, max=500)]
    )
    debut_retrait = DateTimeLocalField(
        "Début du retrait", format="%Y-%m-%dT%H:%M", validators=[DataRequired()]
    )
    fin_retrait = DateTimeLocalField(
        "Fin du retrait", format="%Y-%m-%dT%H:%M", validators=[DataRequired()]
    )
    submit = SubmitField("Publier le panier")
