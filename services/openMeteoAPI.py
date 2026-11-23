import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import warnings


class OpenMeteoError(Exception):
    """Erreur liée à l'API Open-Meteo : réseau, HTTP, quota ou réponse inattendue."""

class OpenMeteoClient:
    """Client HTTP pour l'API Open-Meteo, avec cache et gestion du quota."""

    BASE_URL = "https://climate-api.open-meteo.com/v1/climate"
    ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
    DELAIS_RETRY = (0, 5, 15, 30)  # 4 tentatives max, avec des pauses de plus en plus longues

    def __init__(self, api_key=None, cache_dir=None, env_path=None, timeout=60):
        """Prépare le client.
        Args:
            api_key   : clé API. Si absente, on la cherche dans l'environnement ou le .env.
            cache_dir : dossier du cache. Par défaut : <dossier du script>/data/cache.
            env_path  : chemin du fichier .env. Par défaut : <dossier du script>/.env.
            timeout   : délai d'attente maximal par requête, en secondes.
        """
        # Les chemins par défaut sont relatifs à ce fichier
        dossier_script = os.path.dirname(os.path.abspath(__file__))
        self.cache_dir = cache_dir or os.path.join(dossier_script, "data", "cache")
        self.timeout = timeout

        env_path = env_path or os.path.join(dossier_script, ".env")
        self.api_key = api_key or self._charger_cle_api(env_path)

    # ------------------------------------------------------------------
    # Clé API
    # ------------------------------------------------------------------

    def _charger_cle_api(self, chemin_env):
        """Cherche la clé API et la retourne (ou None si elle est introuvable)."""
        # 1. Variable d'environnement (prioritaire)
        cle = os.environ.get("OPENMETEO_API_KEY", "").strip()
        if cle:
            return cle

        # 2. Fichier .env (s'il n'existe pas, on n'utilisera pas de clé)
        if not os.path.isfile(chemin_env):
            return None

        try:
            with open(chemin_env, encoding="utf-8") as fichier:
                for ligne in fichier:
                    ligne = ligne.strip()
                    # On saute les lignes vides et les commentaires (# ...)
                    if not ligne or ligne.startswith("#"):
                        continue
                    # Découpe "NOM=valeur" au premier "="
                    nom, separateur, valeur = ligne.partition("=")
                    if separateur and nom.strip() == "OPENMETEO_API_KEY":
                        return valeur.strip().strip("\"'") or None
        except OSError:
            pass  # fichier illisible : on continue sans clé
        return None

    # ------------------------------------------------------------------
    # Cache
    # ------------------------------------------------------------------

    def _chemin_cache(self, params, base_url):
        """Retourne le chemin du fichier de cache associé à une requête."""
        empreinte = dict(params)
        if base_url != self.BASE_URL:
            empreinte["_url"] = base_url
        texte = json.dumps(empreinte, sort_keys=True)
        # Transforme le texte des paramètres en une empreinte MD5 de 32 caractères, servant de nom unique au fichier de cache
        signature = hashlib.md5(texte.encode("utf-8")).hexdigest()
        return os.path.join(self.cache_dir, f"{signature}.json")

    def est_en_cache(self, params, base_url=None):
        """Indique si la réponse à cette requête est déjà stockée sur le disque.
        Args:
            params   : paramètres de la requête (dictionnaire).
            base_url : URL de l'API (par défaut BASE_URL).
        Returns:
            True si le fichier de cache existe, False sinon.
        """
        base_url = base_url or self.BASE_URL
        return os.path.isfile(self._chemin_cache(params, base_url))

    def _lire_cache(self, chemin):
        """Lit un fichier de cache et retourne son contenu (dictionnaire)."""
        if not os.path.isfile(chemin):
            return None
        try:
            with open(chemin, encoding="utf-8") as fichier:
                donnees = json.load(fichier)
        except (OSError, json.JSONDecodeError):
            return None
        return donnees if isinstance(donnees, dict) else None

    def _ecrire_cache(self, chemin, donnees):
        """Enregistre une réponse de l'API dans un fichier JSON."""
        try:
            os.makedirs(self.cache_dir, exist_ok=True)  # crée le dossier s'il manque
            with open(chemin, "w", encoding="utf-8") as fichier:
                json.dump(donnees, fichier)
        except OSError as exc:
            warnings.warn(
                f"Écriture dans le cache impossible ({chemin}) : {exc}",
                RuntimeWarning,
            )

    # ------------------------------------------------------------------
    # Appel HTTP
    # ------------------------------------------------------------------

    def _construire_url(self, params, base_url):
        """Assemble l'URL finale : adresse de l'API + paramètres encodés (?a=1&b=2)."""
        if self.api_key:
            base_url = base_url.replace("https://", "https://customer-", 1)
            params = {**params, "apikey": self.api_key}  # copie : `params` reste intact
        return f"{base_url}?{urllib.parse.urlencode(params)}"

    def _lire_raison_erreur(self, erreur):
        """Extrait le message d'explication d'une erreur HTTP (HTTPError)."""
        try:
            contenu = erreur.read().decode("utf-8", errors="replace")
            donnees = json.loads(contenu)
            if isinstance(donnees, dict) and donnees.get("reason"):
                return str(donnees["reason"])
            return contenu.strip()
        except Exception:
            # Corps illisible ou non JSON : on se rabat sur la raison HTTP standard
            return str(erreur.reason or "")

    def requete(self, params, base_url=None):
        """Envoie une requête à l'API et retourne la réponse JSON (dictionnaire).

        Déroulement :
          1. si la réponse est déjà dans le cache, on la retourne ;
          2. sinon on interroge l'API, avec jusqu'à 4 tentatives si le quota est dépassé (HTTP 429) ;
          3. une réponse valide est enregistrée dans le cache avant d'être retournée.
        Args:
            params   : paramètres de la requête (dictionnaire).
            base_url : URL de l'API.
        """
        base_url = base_url or self.BASE_URL
        chemin_cache = self._chemin_cache(params, base_url)

        # 1. Regarder dans le cache
        donnees = self._lire_cache(chemin_cache)
        if donnees is not None:
            return donnees

        # 2. Sinon, appel réseau
        for attente in self.DELAIS_RETRY:
            if attente > 0:
                time.sleep(attente)

            # L'URL est reconstruite à chaque tentative car self.api_key peut changer
            url = self._construire_url(params, base_url)

            try:
                with urllib.request.urlopen(url, timeout=self.timeout) as reponse:
                    donnees = json.load(reponse)
                if not isinstance(donnees, dict):
                    raise OpenMeteoError("Format de réponse inattendu de l'API.")
                self._ecrire_cache(chemin_cache, donnees)  # 3. mémorisation
                return donnees

            except urllib.error.HTTPError as exc:
                # Le serveur a répondu, mais avec un code d'erreur.
                if exc.code == 429:  # quota dépassé : on passe à la tentative suivante
                    continue

                raison = self._lire_raison_erreur(exc)

                # Clé API refusée : on abandonne la clé et on relance toute la requête en mode gratuit.
                cle_refusee = exc.code in (400, 401, 403) and "api key" in raison.lower()
                if self.api_key and cle_refusee:
                    warnings.warn(
                        "Clé API Open-Meteo refusée : bascule vers l'accès gratuit.",
                        RuntimeWarning,
                    )
                    self.api_key = None
                    return self.requete(params, base_url)

                detail = f" ({raison})" if raison else ""
                raise OpenMeteoError(f"Erreur HTTP {exc.code} lors de l'appel API{detail}.") from exc

            except urllib.error.URLError as exc:
                # Le serveur n'a pas pu être joint (pas de connexion, DNS...)
                raise OpenMeteoError(f"Erreur réseau lors de la connexion à l'API : {exc.reason}") from exc

            except TimeoutError as exc:
                # Le serveur n'a pas répondu dans le délai `self.timeout`
                raise OpenMeteoError(f"Délai d'attente dépassé ({self.timeout} s) pour l'API.") from exc

            except json.JSONDecodeError as exc:
                # Le serveur a répondu, mais pas avec du JSON valide
                raise OpenMeteoError("Réponse JSON invalide reçue depuis l'API.") from exc

        # La boucle s'est terminée sans return : toutes les tentatives ont reçu un 429
        raise OpenMeteoError("Quota de requêtes dépassé (HTTP 429) après plusieurs tentatives.")

    # ------------------------------------------------------------------
    # Méthode métier
    # ------------------------------------------------------------------

    def recuperer_tmin(self, lat, long, debut, fin, modele="MRI_AGCM3_2_S"):
        """Récupère les températures minimales journalières d'un lieu sur une période.
        Args:
            lat   : latitude en degrés décimaux, entre -90 et 90.
            long  : longitude en degrés décimaux, entre -180 et 180.
            debut : premier jour, au format "AAAA-MM-JJ".
            fin   : dernier jour (inclus), au format "AAAA-MM-JJ".
            modele     : modèle climatique Open-Meteo (par défaut MRI_AGCM3_2_S).
        Returns:
            Un dictionnaire de deux listes de même longueur :
            {"date": ["2019-01-01", ...], "t_min": [2.1, ...]}
            (températures en °C, à la même position que la date correspondante).
        """
        # Vérification des arguments avant tout appel réseau
        if not (-90 <= lat <= 90) or not (-180 <= long <= 180):
            raise ValueError("Coordonnées géographiques invalides (latitude ou longitude hors bornes).")
        # Le format AAAA-MM-JJ permet de comparer les dates comme du simple texte
        if debut > fin:
            raise ValueError("La date de début doit être antérieure ou égale à la date de fin.")

        # La correction de biais par défaut est conservée pour assurer la cohérence entre modèles.
        params = {"latitude": lat, "longitude": long, "start_date": debut, "end_date": fin, "models": modele, "daily": "temperature_2m_min"}
        reponse = self.requete(params)

        # Vérification de la réponse : l'API doit fournir un bloc "daily" non vide
        daily = reponse.get("daily")
        if not isinstance(daily, dict) or not daily.get("time"):
            raise OpenMeteoError("Aucune donnée journalière retournée (vérifier le modèle ou la période).")

        dates = daily["time"]
        temperatures = daily.get("temperature_2m_min", [])
        # Chaque date doit avoir sa température, sinon les deux listes seraient décalées
        if len(dates) != len(temperatures):
            raise OpenMeteoError("Données incohérentes : le nombre de dates diffère des températures.")

        return {"date": dates, "t_min": temperatures}

# Test de l'API
if __name__ == "__main__":
    client = OpenMeteoClient()
    mode = "serveurs dédiés (clé API)" if client.api_key else "API publique"
    print(f"Mode : {mode}")

    try:
        # Toulouse (43.60 N, 1.44 E), année 2019
        resultat = client.recuperer_tmin(43.60, 1.44, "2019-01-01", "2019-12-31")
        print(
            f"Jours récupérés : {len(resultat['date'])} | "
            f"Exemple : {resultat['date'][0]} -> {resultat['t_min'][0]} °C"
        )
    except (OpenMeteoError, ValueError) as erreur:
        print(f"Échec de la récupération : {erreur}")