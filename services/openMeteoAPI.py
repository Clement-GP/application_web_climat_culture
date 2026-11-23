# -*- coding: utf-8 -*-
"""Client pour l'API Open-Meteo Climate avec cache disque et gestion des erreurs."""

import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import warnings
from typing import Any


class OpenMeteoError(Exception):
    """Exception levée lors d'une erreur liée à l'API Open-Meteo."""


class OpenMeteoClient:
    """Client HTTP pour récupérer les séries climatiques Open-Meteo."""

    BASE_URL = "https://climate-api.open-meteo.com/v1/climate"
    ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
    DELAIS_RETRY = (0, 5, 15, 30)

    def __init__(
        self,
        api_key: str | None = None,
        cache_dir: str | None = None,
        env_path: str | None = None,
        timeout: int = 60,
    ) -> None:
        dossier_script = os.path.dirname(os.path.abspath(__file__))
        self.cache_dir = cache_dir or os.path.join(dossier_script, "data", "cache")
        self.timeout = timeout
        self.api_key = api_key or self._charger_cle_api(
            env_path or os.path.join(dossier_script, ".env")
        )

    @staticmethod
    def _charger_cle_api(chemin_env: str) -> str | None:
        """Charge la clé API depuis l'environnement ou un fichier .env."""
        cle = os.environ.get("OPENMETEO_API_KEY", "").strip()
        if not cle and os.path.isfile(chemin_env):
            try:
                with open(chemin_env, encoding="utf-8-sig") as f:
                    for ligne in f:
                        ligne = ligne.strip()
                        if not ligne or ligne.startswith("#"):
                            continue
                        nom, sep, valeur = ligne.partition("=")
                        if sep and nom.strip() == "OPENMETEO_API_KEY":
                            cle = valeur.strip().strip("\"'")
                            break
            except OSError:
                return None
        return cle or None

    @staticmethod
    def _url_client(base_url: str) -> str:
        """Convertit une URL publique en URL dédiée aux comptes avec clé API."""
        return base_url.replace("https://", "https://customer-", 1)

    @staticmethod
    def _extraire_raison_erreur(erreur: urllib.error.HTTPError) -> str:
        """Extrait le message d'erreur renvoyé par l'API."""
        try:
            contenu = erreur.read().decode("utf-8", errors="replace")
            donnees = json.loads(contenu)
            if isinstance(donnees, dict) and donnees.get("reason"):
                return str(donnees["reason"])
            return contenu.strip()
        except Exception:
            return str(erreur.reason or "")

    @staticmethod
    def _est_refus_cle(code_http: int, raison: str) -> bool:
        """Vérifie si l'erreur HTTP provient d'une clé API invalide ou expirée."""
        return code_http in (400, 401, 403) and "api key" in raison.lower()

    def _chemin_cache(self, params: dict[str, Any], base_url: str) -> str:
        """Calcule le chemin du fichier de cache MD5 associé aux paramètres."""
        empreinte = dict(params)
        if base_url != self.BASE_URL:
            empreinte["_url"] = base_url
        signature = hashlib.md5(
            json.dumps(empreinte, sort_keys=True).encode("utf-8")
        ).hexdigest()
        return os.path.join(self.cache_dir, f"{signature}.json")

    def est_en_cache(self, params: dict[str, Any], base_url: str | None = None) -> bool:
        """Indique si la réponse correspondant aux paramètres existe déjà en cache."""
        url_cible = base_url or self.BASE_URL
        return os.path.isfile(self._chemin_cache(params, url_cible))

    def _lire_cache(self, chemin: str) -> dict[str, Any] | None:
        """Lit une entrée du cache disque si le fichier est lisible et valide."""
        if not os.path.isfile(chemin):
            return None
        try:
            with open(chemin, encoding="utf-8") as f:
                donnees = json.load(f)
            return donnees if isinstance(donnees, dict) else None
        except (OSError, json.JSONDecodeError):
            return None

    def _ecrire_cache(self, chemin: str, donnees: dict[str, Any]) -> None:
        """Sauvegarde une réponse JSON dans le cache disque."""
        try:
            os.makedirs(self.cache_dir, exist_ok=True)
            with open(chemin, "w", encoding="utf-8") as f:
                json.dump(donnees, f)
        except OSError as exc:
            warnings.warn(
                f"Écriture dans le cache impossible ({chemin}) : {exc}",
                RuntimeWarning,
            )

    def requete(self, params: dict[str, Any], base_url: str | None = None) -> dict[str, Any]:
        """Exécute une requête API avec cache local et gestion des limites de débit."""
        url_cible = base_url or self.BASE_URL
        chemin_cache = self._chemin_cache(params, url_cible)

        donnees_cache = self._lire_cache(chemin_cache)
        if donnees_cache is not None:
            return donnees_cache

        for attente in self.DELAIS_RETRY:
            if attente > 0:
                time.sleep(attente)

            if self.api_key:
                query = urllib.parse.urlencode({**params, "apikey": self.api_key})
                url = f"{self._url_client(url_cible)}?{query}"
            else:
                query = urllib.parse.urlencode(params)
                url = f"{url_cible}?{query}"

            try:
                with urllib.request.urlopen(url, timeout=self.timeout) as reponse:
                    donnees = json.load(reponse)
                if not isinstance(donnees, dict):
                    raise OpenMeteoError("Format de réponse inattendu de l'API.")
                self._ecrire_cache(chemin_cache, donnees)
                return donnees

            except urllib.error.HTTPError as exc:
                if exc.code == 429:
                    continue

                raison = self._extraire_raison_erreur(exc)
                if self.api_key and self._est_refus_cle(exc.code, raison):
                    warnings.warn(
                        "Clé API Open-Meteo refusée : bascule vers l'accès gratuit.",
                        RuntimeWarning,
                    )
                    self.api_key = None
                    return self.requete(params, url_cible)

                detail = f" ({raison})" if raison else ""
                raise OpenMeteoError(
                    f"Erreur HTTP {exc.code} lors de l'appel API{detail}."
                ) from exc

            except urllib.error.URLError as exc:
                raise OpenMeteoError(
                    f"Erreur réseau lors de la connexion à l'API : {exc.reason}"
                ) from exc

            except TimeoutError as exc:
                raise OpenMeteoError(
                    f"Délai d'attente dépassé ({self.timeout} s) pour l'API."
                ) from exc

            except json.JSONDecodeError as exc:
                raise OpenMeteoError(
                    "Réponse JSON invalide reçue depuis l'API."
                ) from exc

        raise OpenMeteoError(
            "Quota de requêtes dépassé (HTTP 429) après plusieurs tentatives."
        )

    def recuperer_tmin(
        self,
        latitude: float,
        longitude: float,
        date_debut: str,
        date_fin: str,
        modele: str = "MRI_AGCM3_2_S",
    ) -> dict[str, list[Any]]:
        """Récupère les températures minimales journalières sur une période donnée."""
        if not (-90 <= latitude <= 90) or not (-180 <= longitude <= 180):
            raise ValueError("Coordonnées géographiques invalides (latitude ou longitude hors bornes).")
        if date_debut > date_fin:
            raise ValueError("La date de début doit être antérieure ou égale à la date de fin.")

        # La correction de biais par défaut est conservée pour assurer la cohérence entre modèles.
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "start_date": date_debut,
            "end_date": date_fin,
            "models": modele,
            "daily": "temperature_2m_min",
        }

        donnees = self.requete(params)
        daily = donnees.get("daily")
        if not isinstance(daily, dict) or not daily.get("time"):
            raise OpenMeteoError(
                "Aucune donnée journalière retournée (vérifier le modèle ou la période)."
            )

        dates = daily["time"]
        t_min = daily.get("temperature_2m_min", [])
        if len(dates) != len(t_min):
            raise OpenMeteoError(
                "Données incohérentes : le nombre de dates diffère des températures."
            )

        return {"date": dates, "t_min": t_min}


if __name__ == "__main__":
    client = OpenMeteoClient()
    mode = "serveurs dédiés (clé API)" if client.api_key else "API publique"
    print(f"Mode : {mode}")

    try:
        resultat = client.recuperer_tmin(43.60, 1.44, "2019-01-01", "2019-12-31")
        print(
            f"Jours récupérés : {len(resultat['date'])} | "
            f"Exemple : {resultat['date'][0]} -> {resultat['t_min'][0]} °C"
        )
    except (OpenMeteoError, ValueError) as erreur:
        print(f"Échec de la récupération : {erreur}")
