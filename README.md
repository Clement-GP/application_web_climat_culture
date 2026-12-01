# Climat & Cultures (Agrimat)

Application web d'aide à la décision agricole permettant d'explorer l'évolution climatique d'une commune jusqu'en 2050 et d'évaluer la viabilité de différentes cultures à partir d'indicateurs agro-climatiques et de seuils agronomiques sourcés.

Projet réalisé dans le cadre de la SAÉ 3.01 « Climat & Cultures » du BUT Informatique 2.

Site déployé : [Lien](https://butinfo.alwaysdata.net/)

## Fonctionnalités

- **Sélection d'une projection** : choix d'une commune, d'une culture et d'un horizon temporel de 10 ans.
- **Analyse climatique** : récupération des températures minimales journalières projetées via l'API [Open-Meteo Climate](https://open-meteo.com/en/docs/climate-api) (modèle `MRI_AGCM3_2_S`) et comparaison avec la période de référence 2011-2020.
- **Verdict de viabilité** : calcul du nombre de jours de gel (température minimale ≤ seuil de gel de la culture) et classement de la culture :

  | Jours de gel sur l'horizon | Verdict |
  |---|---|
  | 0 à 1 | `viable` |
  | 2 à 4 | `menacee` |
  | 5 et plus | `non_viable` |

- **Page de résultats** : carte du territoire (Leaflet / OpenStreetMap), statut de la culture et graphiques d'évolution des températures (Chart.js) sur la période passée et sur l'horizon choisi.
- **Historique des recherches** : chaque analyse est enregistrée en base et rattachée au visiteur via un identifiant de session (cookie). Il est possible de consulter l'historique et de supprimer ses données.
- **Cache des appels API** : les réponses d'Open-Meteo sont conservées en mémoire (5 minutes par défaut) pour limiter les appels réseau.
- **Page d'erreur personnalisée** affichant le message de l'exception rencontrée.

## Stack technique

| Couche | Technologies |
|---|---|
| Back-end | Python 3, Flask 3 (Blueprints) |
| Base de données | MySQL / MariaDB, SQLAlchemy 2, PyMySQL |
| Front-end | Templates Jinja2, Bootstrap 5, Leaflet, Chart.js |
| Données climatiques | API Open-Meteo (clé API optionnelle) |
| Tests | `unittest` |

## Architecture

```
application_web_climat_culture/
├── app.py                      # Point d'entrée Flask (enregistrement des blueprints)
├── config.py                   # Chargement de la configuration depuis le .env
├── requirements.txt
├── .env.example                # Modèle du fichier de variables d'environnement
├── controllers/
│   ├── accueil.py              # Route « / »
│   └── projection.py           # Routes /projection, /projection/resultat, /projection/historique, /projection/clear
├── models/
│   ├── db.py                   # Moteur SQLAlchemy et fabrique de sessions
│   └── dimension.py            # Tables de dimensions et de faits (modèle en étoile)
├── services/
│   ├── openMeteoAPI.py         # Client HTTP Open-Meteo (retries sur HTTP 429, repli sans clé API)
│   └── cachedOpenMeteoAPI.py   # Décorateur ajoutant un cache mémoire à durée de vie (TTL)
├── scripts/
│   └── create_tables.py        # Création des tables en base
├── utils/
│   └── sessionFlask.py         # Identifiant de session du visiteur
├── templates/                  # Vues Jinja2 (accueil, projection, resultat, historique, error)
├── static/                     # CSS et images
└── tests/                      # Tests unitaires des clients Open-Meteo
```

### Modèle de données

Le schéma est un modèle en étoile centré sur la table de faits `fact_indicateur`.

| Table | Rôle |
|---|---|
| `dim_commune` | Communes (code INSEE, nom, latitude, longitude, altitude) |
| `dim_culture` | Cultures et seuils agronomiques (température de base, seuil de gel, besoin en eau, températures optimales, seuil de stress thermique, source) |
| `dim_temps` | Horizons de projection (année d'horizon, date de début, date de fin) |
| `dim_modele` | Modèles climatiques |
| `fact_indicateur` | Indicateurs calculés par projection (jours de gel, GDD, jours de stress thermique, bilan hydrique, verdict) et identifiant de session du visiteur |
| `utilisateur` | Comptes utilisateurs (table prévue, non utilisée pour l'instant) |

## Prérequis

- Python 3.10 ou supérieur
- Un serveur MySQL ou MariaDB accessible
- Un accès internet (API Open-Meteo, CDN Bootstrap / Leaflet / Chart.js, tuiles OpenStreetMap)

## Installation

1. **Cloner le dépôt**

   ```bash
   git clone https://github.com/Clement-GP/application_web_climat_culture.git
   cd application_web_climat_culture
   ```

2. **Créer et activer un environnement virtuel**

   ```bash
   python -m venv .venv
   ```

   - Windows : `.\.venv\Scripts\activate`
   - Linux / macOS : `source .venv/bin/activate`

3. **Installer les dépendances**

   ```bash
   pip install -r requirements.txt
   ```

4. **Configurer les variables d'environnement** : copier `.env.example` vers `.env` puis renseigner les valeurs.

   | Variable | Description |
   |---|---|
   | `DB_USER` | Utilisateur de la base de données |
   | `DB_PASSWORD` | Mot de passe de la base de données |
   | `DB_HOST` | Hôte (et port si nécessaire) du serveur MySQL |
   | `DB_NAME` | Nom de la base de données (à créer au préalable) |
   | `SECRET_KEY_FLASK` | Clé secrète Flask utilisée pour signer le cookie de session |
   | `OPENMETEO_API_KEY` | Clé API Open-Meteo (optionnelle : si elle est absente ou refusée, l'API publique gratuite est utilisée) |

   > Le fichier `.env` contient des secrets : il est ignoré par Git et ne doit jamais être versionné.

5. **Créer les tables**

   ```bash
   python -m scripts.create_tables
   ```

6. **Alimenter les tables de dimensions** : `dim_commune`, `dim_culture`, `dim_temps` et `dim_modele` doivent contenir des données pour que le formulaire de sélection fonctionne. Elles ne sont pas remplies par `create_tables.py`.

   L'analyse utilise actuellement le modèle d'identifiant `1` : `dim_modele` doit donc contenir au moins une ligne.

## Lancer l'application

```bash
python app.py
```

L'application est alors disponible sur <http://127.0.0.1:5000>.

## Routes

| Route | Description |
|---|---|
| `/` | Page d'accueil |
| `/projection` | Formulaire de sélection (commune, culture, horizon) |
| `/projection/resultat` | Résultat de l'analyse (paramètres `commune`, `culture`, `horizon`) |
| `/projection/historique` | Historique des recherches du visiteur |
| `/projection/clear` | Suppression des données du visiteur |

Si une projection identique (même commune, culture et horizon) a déjà été réalisée par le visiteur, il est redirigé vers l'historique plutôt que d'être recalculée.

## Tests

Les tests unitaires portent sur le client Open-Meteo et son cache (les appels réseau sont simulés, aucune connexion n'est nécessaire) :

```bash
python -m unittest discover -s tests -v
```

Sous Windows avec l'environnement virtuel :

```bash
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Chaque module des services peut aussi être lancé directement pour une démonstration en ligne de commande (`python services/openMeteoAPI.py`, `python services/cachedOpenMeteoAPI.py`).

## État d'avancement

Fonctionnalités prévues mais pas encore implémentées :

- calcul des indicateurs GDD (degrés-jours de croissance), du stress thermique et du bilan hydrique (enregistrés à `0` pour l'instant) ;
- verdict fondé uniquement sur les jours de gel ;
- choix du modèle climatique (le modèle `1` est utilisé par défaut) ;
- authentification des utilisateurs (le bouton « Se connecter » et la table `utilisateur` sont des préparatifs) ;
- pages « Mentions légales », « À propos » et « FAQ » (liens du pied de page).
