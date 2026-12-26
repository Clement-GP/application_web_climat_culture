# Climat & Cultures (Agrimat)

Application web d'aide à la décision agricole : l'utilisateur choisit une **commune**, une **culture** et un **horizon** (2050), l'application interroge des projections climatiques, calcule des indicateurs agro-climatiques à partir des seuils de la culture et présente l'évolution attendue, avec la fourchette entre plusieurs modèles climatiques.

Projet réalisé dans le cadre de la SAÉ 3.01 « Climat & Cultures » (BUT Informatique 2, IUT Créteil-Vitry, 2026-2027).

Question fil rouge : *« Comment le climat de ma commune va-t-il évoluer d'ici 2050, et quelles cultures y resteront viables ? »*

Site déployé : <https://butinfo.alwaysdata.net/>
Repo github : <https://github.com/Clement-GP/application_web_climat_culture>

> **Lecture critique obligatoire.** Une projection climatique n'est pas une prévision météo. Les modèles d'Open-Meteo sont corrigés pour reproduire les moyennes, pas les extrêmes : les chiffres absolus (jours de gel, jours de stress thermique) sont moins fiables que leur **évolution**. L'application affiche donc le passé réel, l'évolution simulée par chaque modèle et un « futur corrigé » (voir [Calcul des indicateurs](#calcul-des-indicateurs)).

## Sommaire

1. [Fonctionnalités](#fonctionnalités)
2. [Stack technique](#stack-technique)
3. [Architecture](#architecture)
4. [Modèle de données](#modèle-de-données)
5. [Calcul des indicateurs](#calcul-des-indicateurs)
6. [Client Open-Meteo et cache](#client-open-meteo-et-cache)
7. [Comptes, sessions et RGPD](#comptes-sessions-et-rgpd)
8. [Prérequis et installation](#prérequis-et-installation)
9. [Configuration](#configuration)
10. [Peuplement des dimensions](#peuplement-des-dimensions)
11. [Lancer l'application](#lancer-lapplication)
12. [Routes](#routes)
13. [Tests](#tests)
14. [Déploiement sur AlwaysData](#déploiement-sur-alwaysdata)
15. [Tâche planifiée](#tâche-planifiée)
16. [Limites connues et travaux restants](#limites-connues-et-travaux-restants)
17. [Sources, licences et crédits](#sources-licences-et-crédits)

## Fonctionnalités

- **Sélection d'une projection** : formulaire commune × culture × horizon.
- **Récupération du climat** : séries journalières de températures minimale, maximale, moyenne et de précipitations via l'API [Open-Meteo Climate](https://open-meteo.com/en/docs/climate-api) pour le futur, et via l'API d'archive Open-Meteo pour le passé réel.
- **Comparaison multi-modèles** : l'analyse est faite pour **chaque modèle présent dans `dim_modele`**. L'écart entre modèles est affiché sous forme de fourchette (incertitude inter-modèles).
- **Cinq indicateurs** calculés par période et par modèle : jours de gel, jours de stress thermique, degrés-jours de croissance (GDD), jours à température optimale, pluie annuelle moyenne.
- **Page de résultats** : carte de la commune (Leaflet / OpenStreetMap), chiffres clés, tableaux « réel passé / modèles passé / modèles horizon / évolution / futur corrigé » et graphiques (Chart.js) avec la fourchette entre modèles.
- **Historique** des recherches, rattaché à un visiteur anonyme (identifiant de session dans un cookie signé) ou à un compte.
- **Comptes utilisateurs** : création, connexion, changement de mot de passe, suppression du compte.
- **Suppression des données** : bouton « Supprimer mes données » et nettoyage automatique des recherches d'un visiteur anonyme qui quitte le site.
- **Page À propos** : sources des seuils agronomiques par culture, technologies utilisées et crédit Open-Meteo.

## Stack technique

| Couche | Technologies |
| --- | --- |
| Back-end | Python 3, Flask 3 (Blueprints), Flask-Login |
| Base de données | MySQL / MariaDB, SQLAlchemy 2, PyMySQL |
| Sécurité des mots de passe | bcrypt avec « poivre » (HMAC-SHA256) |
| Front-end | Jinja2, Bootstrap 5.0.2, Leaflet 1.9.4, Chart.js 4.4.1 |
| Données climatiques | Open-Meteo Climate API et Archive API |
| Tests | `unittest` |
| Hébergement | AlwaysData (plan gratuit) |

## Architecture

```
application_web_climat_culture/
├── app.py                        # Point d'entrée Flask : blueprints, Flask-Login, durée de session
├── wsgi.py                       # Point d'entrée WSGI (AlwaysData) : variable « application »
├── config.py                     # Configuration lue depuis l'environnement (.env)
├── requirements.txt
├── .env.example                  # Modèle des variables d'environnement
├── controllers/
│   ├── accueil.py                # « / » et « /apropos »
│   ├── projection.py             # Formulaire, résultat, historique, actualisation, suppression
│   └── utilisateur.py            # Connexion, création, compte, mot de passe, suppression
├── models/
│   ├── db.py                     # Moteur SQLAlchemy et fabrique de sessions
│   ├── dimension.py              # Tables de dimensions et de faits (modèle en étoile)
│   ├── indicateurs_utils.py      # Logique métier : récupération, calcul, résumé, historique
│   ├── sources.py                # Sources des seuils et technologies (page À propos)
│   ├── utilisateurConnecte.py    # Intégration Flask-Login
│   └── utilisateur_utils.py      # Création / modification / suppression de comptes
├── services/
│   ├── openMeteoAPI.py          # Client HTTP Open-Meteo (timeout, retries sur HTTP 429)
│   └── cachedOpenMeteoAPI.py    # Décorateur : cache mémoire à durée de vie (TTL)
├── utils/
│   ├── MotDePasse.py             # Hachage bcrypt + poivre
│   └── sessionFlask.py           # Identifiant de session du visiteur
├── scripts/
│   ├── create_tables.py          # Création des tables
│   └── supprimer_inactifs.py     # Purge des comptes inactifs (30 jours)
├── templates/                    # Vues Jinja2 (accueil, projection, utilisateur, erreur)
├── static/                       # CSS, images, JavaScript de la page À propos
└── tests/
    ├── test_openMeteoAPI.py      # Tests du client HTTP
    ├── test_CachedOpenMeteoAPI.py# Tests du cache
    └── indicateurs/              # Amorçage fourni : référentiel, séries d'exemple, script de test
```

## Modèle de données

Modèle en étoile. Le climat ne dépend pas de la culture : la culture est une grille de lecture appliquée aux séries climatiques.

| Table | Type | Rôle |
| --- | --- | --- |
| `dim_commune` | Dimension | Code INSEE (clé), nom, latitude, longitude, altitude |
| `dim_culture` | Dimension | Nom, température de base, GDD de maturité (facultatif), seuil de gel, besoin en eau, températures optimales min / max, seuil de stress thermique, source |
| `dim_temps` | Dimension | Périodes : année d'horizon, date de début, date de fin. **`id_temps = 1` désigne la période passée de référence** (constante `ID_TEMPS_PASSE`) |
| `dim_modele` | Dimension | Modèles climatiques (nom utilisé dans l'appel API) |
| `fact_combinaison` | Pivot | Une ligne par couple (commune, période). Unicité sur `(code_insee, id_temps)` |
| `fact_indicateur` | **Table de faits** | Indicateurs d'une combinaison pour un modèle. `id_modele = NULL` désigne les **données réelles** (archive). Unicité sur `(id_combinaison, id_modele)` |
| `utilisateur` | Comptes | Identifiant, mot de passe haché, date de dernière activité |
| `fact_historique` | Journal | Relie un visiteur (`id_session`) ou un compte (`identifiant`) à une combinaison et à la culture consultée |

Les séries journalières brutes (`Serie_Climat`) ne sont **pas stockées** en base : elles sont récupérées par l'API puis transformées en indicateurs. Seuls les indicateurs calculés sont conservés.

## Calcul des indicateurs

Pour chaque période (passé et horizon) et chaque modèle, `models/indicateurs_utils.py` calcule des valeurs **annuelles moyennes** sur la période :

| Indicateur | Série utilisée | Seuil de la culture | Résultat |
| --- | --- | --- | --- |
| Jours de gel | `temperature_2m_min` | `seuil_gel_c` | Nombre moyen de jours par an |
| Jours de stress thermique | `temperature_2m_max` | `seuil_stress_thermique_c` | Nombre moyen de jours par an |
| GDD | `temperature_2m_mean` | `t_base_c` | Degrés-jours cumulés par an |
| Jours à température optimale | `temperature_2m_mean` | `t_opt_min_c`, `t_opt_max_c` | Nombre moyen de jours par an |
| Pluie annuelle | `precipitation_sum` | — | Cumul moyen en mm par an (stocké dans la colonne `bilan_hydrique`) |

Les jours dont la valeur est manquante sont ignorés. Une série entièrement vide provoque une erreur plutôt qu'un faux zéro.

### « Futur corrigé » (méthode des anomalies)

Les modèles sous-estiment ou surestiment certains extrêmes. Pour ne pas présenter un chiffre brut de modèle comme une vérité, la page de résultats applique, **modèle par modèle** :

```
futur corrigé = max(0, réel passé + (futur du modèle − passé du modèle))
```

Le réel passé vient de l'archive Open-Meteo (`id_modele = NULL`). L'évolution est celle simulée par chaque modèle. Les valeurs affichées sont des fourchettes « min à max » sur les modèles.

Limite : cette correction additive est raisonnable pour des comptes de jours et des cumuls de températures, plus discutable pour la pluie. Elle ne corrige pas la déformation des extrêmes par la correction de biais d'Open-Meteo.

## Client Open-Meteo et cache

- **Un seul appel par période et par modèle** : toutes les variables (`temperature_2m_max`, `temperature_2m_min`, `temperature_2m_mean`, `precipitation_sum`) sont demandées ensemble, ce qui limite la consommation du quota (10 000 appels pondérés par jour et par IP, partagés avec les autres utilisateurs de la même adresse).
- **Appel côté serveur uniquement** : le navigateur ne contacte jamais Open-Meteo.
- **Timeout** de 60 s par requête et **retries sur HTTP 429** avec temporisation `(0, 5, 15, 30)` secondes.
- **Clé API facultative** (`OPENMETEO_API_KEY`) : si elle est absente ou refusée, le client se replie sur l'API publique gratuite.
- **Archive** : l'API d'archive refuse les dates futures.
- **Cache mémoire** (`CachedOpenMeteoClient`) : durée de vie de 5 minutes, clé = paramètres de la requête. Il est perdu au redémarrage de l'application. Les indicateurs, eux, sont persistés en base : une combinaison déjà calculée n'appelle plus l'API.
- Le modèle climatique n'est jamais écrit en dur dans la logique de calcul : il provient des lignes de `dim_modele`. La correction de biais d'Open-Meteo n'est jamais désactivée.

## Comptes, sessions et RGPD

| Élément | Fonctionnement |
| --- | --- |
| Visiteur anonyme | Identifiant `id_session` tiré au hasard et conservé dans le cookie de session signé (durée : 30 minutes) |
| Compte | Identifiant (32 caractères max) et mot de passe. Le mot de passe est transformé par HMAC-SHA256 avec le poivre (`POIVRE`) puis haché avec bcrypt |
| Isolation | Les recherches sont rattachées à `id_session` ou à `identifiant` : chacun ne voit que les siennes |
| Effacement | « Supprimer mes données » (historique) ; suppression du compte (avec confirmation du mot de passe) ; un visiteur anonyme qui quitte le site déclenche le nettoyage de ses recherches |
| Inactivité | Les comptes sans connexion depuis 30 jours sont supprimés par `scripts/supprimer_inactifs.py` |

Données personnelles stockées : identifiant, mot de passe haché, date de dernière activité, historique de recherches. Les indicateurs agro-climatiques (`fact_indicateur`) ne sont pas des données personnelles et sont partagés.

## Prérequis et installation

- Python 3.10 ou supérieur
- Un serveur MySQL ou MariaDB
- Un accès internet (API Open-Meteo, CDN Bootstrap / Leaflet / Chart.js, tuiles OpenStreetMap)

```bash
git clone https://github.com/Clement-GP/application_web_climat_culture.git
cd application_web_climat_culture

python -m venv .venv
# Windows       : .\.venv\Scripts\activate
# Linux / macOS : source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env        # puis renseigner les valeurs (voir ci-dessous)
python -m scripts.create_tables
```

Le dossier `.venv`, le fichier `.env` et les caches Python ne doivent jamais être versionnés ni livrés.

## Configuration

Les variables sont lues depuis l'environnement ou le fichier `.env` (modèle : `.env.example`).

| Variable | Obligatoire | Description |
| --- | --- | --- |
| `DB_USER` | oui | Utilisateur MySQL |
| `DB_PASSWORD` | oui | Mot de passe MySQL |
| `DB_HOST` | oui | Hôte (et port si nécessaire) du serveur MySQL |
| `DB_NAME` | oui | Nom de la base (à créer au préalable) |
| `SECRET_KEY_FLASK` | oui | Clé secrète qui signe le cookie de session. Générer une valeur longue : `python -c "import secrets; print(secrets.token_hex(32))"` |
| `POIVRE` | oui | Poivre utilisé avant le hachage bcrypt des mots de passe. Générer une valeur aléatoire propre à votre déploiement |
| `OPENMETEO_API_KEY` | non | Clé Open-Meteo (non nécessaire pour l'API gratuite) |

> Le fichier `.env` contient des secrets : il est ignoré par Git. Une clé commitée est une clé compromise : si cela arrive, révoquez-la immédiatement.

## Peuplement des dimensions

`create_tables.py` crée les tables mais **ne les remplit pas**. Avant de pouvoir utiliser le formulaire, il faut insérer des lignes dans `dim_commune`, `dim_culture`, `dim_temps` et `dim_modele`.

Contraintes à respecter :

- `dim_temps` : la ligne d'identifiant `1` doit être la période **passée** de référence ; les autres lignes sont les horizons proposés. Les dates sont stockées au format `AAAA-MM-JJ`.
- `dim_modele` : `nom_modele` doit être le nom exact attendu par l'API (par exemple `MRI_AGCM3_2_S`), 20 caractères au maximum. **Chaque ligne ajoutée est un modèle de plus appelé à chaque consultation** (donc du quota consommé).
- `dim_culture` : chaque seuil doit pointer vers une source réelle, vérifiée. Ne jamais saisir de valeur issue d'une IA sans source.

Exemple illustratif (à adapter à vos données) :

```sql
INSERT INTO dim_temps (id_temps, annee_horizon, date_debut, date_fin) VALUES
  (1, 'Passé', '2011-01-01', '2020-12-31'),
  (2, '2050',  '2046-01-01', '2050-12-31');

INSERT INTO dim_modele (nom_modele) VALUES ('MRI_AGCM3_2_S'), ('EC_Earth3P_HR');
```

Le dossier `tests/indicateurs/` contient un référentiel d'amorçage (`referentiel-cultures.csv`) et des séries d'exemple, utiles pour tester les calculs. Les valeurs d'amorçage sont à vérifier et à sourcer avant tout usage.

## Lancer l'application

```bash
python app.py
```

L'application est disponible sur <http://127.0.0.1:5000>. Le mode debug de `app.py` est réservé au développement local : ne jamais l'activer sur le serveur.

## Routes

| Route | Méthode | Description |
| --- | --- | --- |
| `/` | GET | Accueil |
| `/apropos` | GET | Sources, technologies et crédits |
| `/faq` | GET | Questions fréquentes sur les données, les indicateurs et l'historique |
| `/projection` | GET | Formulaire de sélection |
| `/projection/resultat` | GET | Résultat (paramètres `commune`, `culture`, `horizon`) |
| `/projection/historique` | GET | Historique du visiteur ou du compte |
| `/projection/actualiser` | POST | Supprime les indicateurs d'une combinaison pour forcer leur recalcul |
| `/projection/clear` | POST | Supprime l'historique du visiteur ou du compte |
| `/projection/session/clear` | POST | Nettoyage de l'historique d'un visiteur anonyme qui quitte le site |
| `/utilisateur/formulaireConnexion` | GET | Formulaire de connexion |
| `/utilisateur/connexionUtilisateur` | POST | Connexion |
| `/utilisateur/deconnexionUtilisateur` | GET | Déconnexion (compte requis) |
| `/utilisateur/formulaireUtilisateur` | GET | Formulaire de création de compte |
| `/utilisateur/creationUtilisateur` | POST | Création de compte |
| `/utilisateur/compte` | GET | Page du compte (compte requis) |
| `/utilisateur/formulaireMotDePasse` | GET | Formulaire de changement de mot de passe (compte requis) |
| `/utilisateur/changerMotDePasse` | POST | Changement de mot de passe (compte requis) |
| `/utilisateur/suppressionUtilisateur` | POST | Suppression du compte (compte requis) |

## Tests

Les tests unitaires couvrent le client Open-Meteo et son cache, les indicateurs agro-climatiques, la correction par anomalies, l'isolation des historiques et les routes Flask. Les appels réseau et les accès à la base sont simulés : aucune connexion n'est nécessaire.

```bash
python -m unittest discover -s tests -v
```

Les modules `services/openMeteoAPI.py` et `services/cachedOpenMeteoAPI.py` peuvent aussi être lancés directement pour une démonstration en ligne de commande.

La page [FAQ](/faq) rappelle notamment la provenance des données, la licence CC BY 4.0 d'Open-Meteo, les limites d'interprétation et la méthode de correction par anomalies.

## Déploiement sur AlwaysData

Procédure à suivre depuis un compte vide. Elle doit être testée depuis une machine qui n'est pas la vôtre.

1. **Compte** : Nécessite un compte AlwaysData.
2. **Base de données** : une base de données MYsql avec les tables décrites plus tôt.
3. **Code** : en SSH, `git clone` le dépôt dans `~/www/`, puis `git pull` pour chaque redéploiement.
4. **Environnement Python** :

   ```bash
   cd ~/www/application_web_climat_culture
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

   Ne jamais envoyer `venv/`, `.env`, `.git/` ni `__pycache__/` par SFTP.
5. **Variables d'environnement** : renseigner `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_NAME`, `SECRET_KEY_FLASK` et `POIVRE` dans la configuration du site (pas dans un fichier du dépôt).
6. **Site** : dans l'administration (Web > Sites), déclarer un site de type **Python WSGI** avec :
   - chemin de l'application : `wsgi:application` ;
   - répertoire de travail : le dossier du projet ;
   - répertoire du virtualenv : `venv` ;
   - version de Python : celle utilisée pour créer le virtualenv.
7. **Tables et données** : exécuter `python -m scripts.create_tables` sur le serveur, puis insérer les dimensions.
8. **Vérifier** : ouvrir l'URL du site, lancer une consultation, puis relire les logs en cas d'échec (`~/admin/logs/uwsgi/` ou depuis l'administration web).

## Tâche planifiée

La purge des comptes inactifs doit être lancée régulièrement. Sur AlwaysData : Avancé > Tâches planifiées, commande :

```bash
~/www/application_web_climat_culture/venv/bin/python -m scripts.supprimer_inactifs
```

exécutée depuis le dossier du projet, une fois par jour.

## Sources, licences et crédits

- **Données climatiques** : [Open-Meteo.com](https://open-meteo.com/), licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). La mention est obligatoire dans l'interface.

  ```html
  Données climatiques : <a href="https://open-meteo.com/">Open-Meteo.com</a>,
  sous licence <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>
  ```

- **Seuils agronomiques** : instituts techniques (ARVALIS, Terres Inovia, ITB, IFV, France Olive), FAO (FAO-56, ECOCROP). Le détail par culture figure dans la page À propos (`models/sources.py`).
- **Cartographie** : © contributeurs [OpenStreetMap](https://www.openstreetmap.org/copyright), [Leaflet](https://leafletjs.com/).
- **Graphiques** : [Chart.js](https://www.chartjs.org/).
- **Interface** : [Bootstrap](https://getbootstrap.com/).
- **Règle du projet** : l'IA n'est jamais la source d'une valeur. Toute valeur retenue pointe vers une source réelle et vérifiée.
