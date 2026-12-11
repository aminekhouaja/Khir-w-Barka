# Khir w Barka (nom de code du projet : TGTG Tunisie)

Application web de vente de paniers surprises d'invendus alimentaires à prix
réduit (inspirée de Too Good To Go), adaptée à la Tunisie.
Mini-projet de Génie logiciel — ISI, L2-CS, 2026/2027.

**Technologies :** Python 3, Flask, SQLAlchemy (SQLite), Flask-Login, Flask-WTF,
Bootstrap 5, pytest.

## Installation

Ouvrir un terminal dans le dossier du projet.

**Windows (PowerShell)**

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux**

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Lancer l'application

```bash
flask --app run init-db     # crée la base de données (instance/tgtg.db)
flask --app run seed        # ajoute des données de démonstration
flask --app run run --debug # démarre le serveur sur http://127.0.0.1:5000
```

Comptes de démonstration (mot de passe : `demo1234`) :

| Rôle | E-mail |
|---|---|
| Client | client@demo.tn |
| Commerçant | boulangerie@demo.tn |
| Commerçant | patisserie@demo.tn |

> Design : identité « Khir w Barka » (tickets de paniers, bannière à motif de zellige,
> mode sombre avec le bouton de l'en-tête, menu repliable sur mobile).
>
> Sprint 3 : après le retrait, le client note le commerce (« Mes réservations »),
> ajoute des commerces à ses favoris (page d'un panier, puis « Mes favoris »),
> et la note moyenne s'affiche sur l'accueil et sur la page du panier.
>
> Sprint 2 : le client réserve depuis le détail d'un panier (`/paniers/<id>`),
> retrouve ses codes dans « Mes réservations » et peut annuler avant le
> créneau ; le commerçant confirme le retrait avec le code dans « Réservations ».
>
> Sprint 1 : vous pouvez aussi créer un compte (`/auth/inscription`), vous
> connecter (`/auth/connexion`) et, en tant que commerçant, publier un panier
> (`/paniers/nouveau`). Mot de passe des comptes de démo : `demo1234`.

## Déploiement

Voir [DEPLOIEMENT.md](DEPLOIEMENT.md) : lancement depuis GitHub et hébergement
en ligne sur PythonAnywhere (le fichier `wsgi_pythonanywhere.py` sert de modèle).

## Tests et qualité du code

```bash
pytest                # lance les tests et affiche la couverture
flake8                # vérifie le style PEP 8
```

## Structure du projet

```
tgtg-tunisie/
|-- app/
|   |-- __init__.py       # fabrique de l'application (create_app)
|   |-- extensions.py     # base de données, gestion de connexion, CSRF
|   |-- models.py         # modèles (diagramme de classes)
|   |-- main.py           # page d'accueil
|   |-- commands.py       # commandes init-db et seed
|   |-- utils.py          # code de retrait, date courante
|   |-- auth/             # inscription, connexion (sprint 1)
|   |-- paniers/          # publication, consultation (sprints 1-2)
|   |-- reservations/     # réservation, annulation, retrait (sprint 2)
|   |-- services/         # règles de gestion (sprint 2)
|   |-- templates/        # pages HTML (Jinja2)
|   `-- static/           # CSS
|-- tests/                # tests pytest
|-- config.py             # configurations (développement, test, production)
|-- run.py                # point d'entrée
`-- requirements.txt
```

## Avancement (Scrum)

- [x] Sprint 0 : structure du projet, modèles, base de données, tests de base
- [x] Sprint 1 : inscription, connexion, publication des paniers
- [x] Sprint 2 : consultation, réservation, annulation, retrait
- [x] Sprint 3 : déploiement, notes et favoris, tests de fin de parcours

## Publier sur GitHub

```bash
git init
git add .
git commit -m "Sprint 0 : structure du projet et modèles"
git branch -M main
git remote add origin https://github.com/<ton-compte>/Khir-w-Barka.git
git push -u origin main
```
