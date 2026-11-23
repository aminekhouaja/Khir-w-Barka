# Déploiement

Deux niveaux de déploiement, du plus simple au plus ambitieux.

1. **GitHub (déploiement de base)** : le dépôt contient le code, l'historique
   (une étiquette par sprint) et ce guide. N'importe qui peut lancer
   l'application en suivant le README.
2. **PythonAnywhere (hébergement en ligne, optionnel)** : l'application tourne
   sur une adresse web. Ce guide décrit cette option pas à pas.

> Le compte gratuit PythonAnywhere (d'après sa page officielle des comptes
> gratuits) permet une seule application web, qui expire au bout d'un mois,
> avec 100 secondes de CPU et 512 Mo de disque. Le HTTPS et SQLite ne sont pas
> mentionnés sur cette page : ils sont à vérifier lors du premier test.

## 1. Déploiement de base : dépôt GitHub

```bash
git clone https://github.com/<compte>/<depot>.git
cd <depot>
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
flask --app run init-db && flask --app run seed
flask --app run run
```

Ouvrir http://127.0.0.1:5000. Les comptes de démonstration sont dans le README.

## 2. Hébergement sur PythonAnywhere

### Étape 1 : préparer le compte

1. Créer un compte gratuit sur pythonanywhere.com (le nom d'utilisateur choisi
   apparaîtra dans l'adresse : `https://<nom>.pythonanywhere.com`).
2. Le dépôt GitHub doit être **public** pour être cloné sans mot de passe. S'il
   est privé, utiliser un jeton d'accès à la place du mot de passe.

### Étape 2 : récupérer le code et installer

Onglet **Consoles** → **Bash** :

```bash
git clone https://github.com/<compte>/<depot>.git tgtg-tunisie
cd tgtg-tunisie
python3 -m venv ~/venv-tgtg
source ~/venv-tgtg/bin/activate
pip install -r requirements.txt
```

Si l'installation échoue à cause de la version de Python, créer le
environnement avec une version plus récente disponible (Flask 3.1 demande
Python 3.9 ou plus).

### Étape 3 : créer la base de données

Toujours dans la console, environnement activé, dans le dossier du projet :

```bash
flask --app run init-db
flask --app run seed        # facultatif : comptes et paniers de démonstration
```

La base est créée dans `instance/tgtg.db`.

### Étape 4 : créer l'application web

Onglet **Web** → **Add a new web app** → **Manual configuration** → choisir la
même version de Python que celle du `venv`. Puis renseigner :

| Champ | Valeur |
|---|---|
| Source code | `/home/<nom>/tgtg-tunisie` |
| Working directory | `/home/<nom>/tgtg-tunisie` |
| Virtualenv | `/home/<nom>/venv-tgtg` |

**Fichier WSGI** (lien « WSGI configuration file » sur la même page) : supprimer
son contenu et y coller celui de `wsgi_pythonanywhere.py`, en adaptant :

- `VOTRE_NOM` : votre nom d'utilisateur PythonAnywhere ;
- la valeur de `SECRET_KEY` : générer une clé avec
  `python -c "import secrets; print(secrets.token_hex(32))"` et la coller. Cette
  clé ne doit **jamais** être publiée sur GitHub.

**Fichiers statiques** (section « Static files ») :

| URL | Répertoire |
|---|---|
| `/static/` | `/home/<nom>/tgtg-tunisie/app/static` |

Activer l'option **Force HTTPS** si elle est proposée, puis cliquer sur le
bouton vert **Reload**.

### Étape 5 : vérifier

Ouvrir `https://<nom>.pythonanywhere.com` et contrôler :

- [ ] l'accueil s'affiche avec les paniers de démonstration ;
- [ ] l'inscription, puis la connexion fonctionnent ;
- [ ] un commerçant publie un panier ;
- [ ] un client réserve, puis le commerçant confirme le retrait ;
- [ ] l'adresse commence par `https://` (BNF-04).

### Mettre à jour après un nouveau sprint

```bash
cd ~/tgtg-tunisie
cp instance/tgtg.db instance/tgtg-$(date +%F).db   # sauvegarde (BNF-15)
git pull
source ~/venv-tgtg/bin/activate
pip install -r requirements.txt
```

puis **Reload** dans l'onglet Web. Si le modèle de données change, la base
doit être migrée ou recréée : prévenir avant de lancer `init-db`, car la
recréer efface les données.

## En cas de problème

| Symptôme | Piste |
|---|---|
| Page d'erreur « Something went wrong » | Onglet Web → **Error log** : la dernière ligne indique la cause. |
| `SECRET_KEY manquante` | La ligne `os.environ["SECRET_KEY"] = ...` du fichier WSGI est absente ou sous l'import. |
| `ModuleNotFoundError` | Le champ Virtualenv est faux, ou `pip install -r requirements.txt` n'a pas été lancé dans le bon environnement. |
| La page s'affiche sans style | La ligne `/static/` est mal renseignée dans « Static files ». |
| On se reconnecte sans cesse (la connexion ne tient pas) | Le site est servi en HTTP : ajouter `os.environ["COOKIE_SECURE"] = "0"` dans le fichier WSGI, avant les imports de l'application, puis **Reload**. |
| Erreur de base de données | Vérifier que `init-db` a été lancé et que `instance/tgtg.db` existe. |

## Si l'hébergement en ligne n'est pas possible

Le déploiement de base (GitHub) suffit pour livrer le projet. La démonstration
se fait alors en local, et le rapport indique honnêtement que BNF-04 (HTTPS) n'a
pas pu être vérifié sur un hébergement réel.
