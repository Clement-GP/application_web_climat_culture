# -*- coding: utf-8 -*-
"""Client HTTP pour l'API Open-Meteo (sans gestion de cache)."""

from datetime import date
import json
import os
import time
from typing import Any
import urllib.error
import urllib.parse
import urllib.request
import warnings


class OpenMeteoError(Exception):
    """Exception levée lors d'une erreur liée aux appels de l'API Open-Meteo."""


class OpenMeteoClient:
    """Client HTTP pur pour récupérer les séries climatiques Open-Meteo."""

    BASE_URL = "https://climate-api.open-meteo.com/v1/climate"
    ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
    DELAIS_RETRY: tuple[int, ...] = (0, 5, 15, 30)

    def __init__(
        self,
        api_key: str | None = None,
        env_path: str | None = None,
        timeout: int = 60,
    ) -> None:
        """Initialise le client Open-Meteo.

        Args:
            api_key: Clé API optionnelle pour accéder aux serveurs dédiés.
            env_path: Chemin vers un fichier `.env` contenant `OPENMETEO_API_KEY`.
            timeout: Délai maximal d'attente des requêtes HTTP en secondes.

        Raises:
            ValueError: Si `timeout` est inférieur ou égal à zéro.
        """
        if timeout <= 0:
            raise ValueError("Le délai d'attente (timeout) doit être strictement positif.")

        self.timeout = timeout
        self.api_key = api_key or self._charger_cle_api(env_path)

    @staticmethod
    def _charger_cle_api(chemin_env: str | None = None) -> str | None:
        """Charge la clé API depuis les variables d'environnement ou un fichier `.env`.

        Args:
            chemin_env: Chemin vers le fichier `.env` à inspecter (optionnel).

        Returns:
            La clé API nettoyée si elle est trouvée et non vide, `None` sinon.
        """
        cle = os.getenv("OPENMETEO_API_KEY")
        if cle:
            cle_nettoyee = cle.strip().strip("\"'")
            if cle_nettoyee:
                return cle_nettoyee

        chemins_a_tester: list[str] = []
        if chemin_env:
            if os.path.isdir(chemin_env):
                chemins_a_tester.append(os.path.join(chemin_env, ".env"))
            else:
                chemins_a_tester.append(chemin_env)
        else:
            dossier_services = os.path.dirname(os.path.abspath(__file__))
            dossier_racine = os.path.dirname(dossier_services)
            chemins_a_tester.extend([
                os.path.join(dossier_racine, ".env"),
                os.path.join(os.getcwd(), ".env"),
                os.path.join(dossier_services, ".env"),
            ])

        for chemin in chemins_a_tester:
            if os.path.isfile(chemin):
                try:
                    with open(chemin, encoding="utf-8-sig") as fichier:
                        for ligne in fichier:
                            ligne = ligne.strip()
                            if not ligne or ligne.startswith("#"):
                                continue
                            nom, sep, valeur = ligne.partition("=")
                            if sep:
                                nom_propre = nom.strip()
                                if nom_propre.startswith("export "):
                                    nom_propre = nom_propre[7:].strip()
                                if nom_propre == "OPENMETEO_API_KEY":
                                    valeur_propre = valeur.strip().strip("\"'")
                                    if valeur_propre:
                                        return valeur_propre
                except OSError:
                    continue

        return None

    @staticmethod
    def _url_client(base_url: str) -> str:
        """Convertit une URL publique en URL dédiée aux comptes munis d'une clé API.

        Args:
            base_url: URL de base publique de l'API Open-Meteo.

        Returns:
            L'URL préfixée par `customer-` pour les accès authentifiés.
        """
        return base_url.replace("https://", "https://customer-", 1)

    def _construire_url(self, params: dict[str, Any], base_url: str) -> str:
        """Construit l'URL complète encodée avec la clé API si elle est configurée.

        Args:
            params: Dictionnaire des paramètres de requête HTTP.
            base_url: URL cible de l'endpoint Open-Meteo.

        Returns:
            L'URL prête à être interrogée par `urllib.request`.
        """
        if self.api_key:
            query = urllib.parse.urlencode({**params, "apikey": self.api_key})
            return f"{self._url_client(base_url)}?{query}"

        query = urllib.parse.urlencode(params)
        return f"{base_url}?{query}"

    @staticmethod
    def _extraire_raison_erreur(erreur: urllib.error.HTTPError) -> str:
        """Extrait un message d'erreur lisible depuis une réponse HTTP en échec.

        Args:
            erreur: Exception `HTTPError` levée lors de l'appel réseau.

        Returns:
            La raison fournie par le serveur ou le libellé HTTP par défaut.
        """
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
        """Détermine si l'échec HTTP est dû à une clé API invalide ou expirée.

        Args:
            code_http: Code de statut HTTP renvoyé par le serveur.
            raison: Message d'erreur extrait du corps de la réponse.

        Returns:
            `True` si l'erreur signale un rejet de clé API, `False` sinon.
        """
        return code_http in (400, 401, 403) and "api key" in raison.lower()

    def requete(
        self, params: dict[str, Any], base_url: str | None = None
    ) -> dict[str, Any]:
        """Exécute directement une requête HTTP GET vers l'API Open-Meteo.

        Gère automatiquement les nouvelles tentatives en cas de limitation de débit
        (HTTP 429) ainsi que le repli vers l'API publique si la clé API est refusée.

        Args:
            params: Paramètres de la requête (coordonnées, dates, variables, etc.).
            base_url: URL d'endpoint alternative (utilise `BASE_URL` par défaut).

        Returns:
            Le dictionnaire JSON désérialisé renvoyé par l'API.

        Raises:
            OpenMeteoError: En cas d'erreur HTTP, réseau, de dépassement de délai,
                de quota épuisé ou de réponse JSON invalide.
        """
        url_cible = base_url or self.BASE_URL

        for attente in self.DELAIS_RETRY:
            if attente > 0:
                time.sleep(attente)

            url = self._construire_url(params, url_cible)

            try:
                with urllib.request.urlopen(url, timeout=self.timeout) as reponse:
                    donnees = json.load(reponse)
                if not isinstance(donnees, dict):
                    raise OpenMeteoError("Format de réponse inattendu de l'API.")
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
        """Récupère les températures minimales journalières pour un point et une période.

        Args:
            latitude: Latitude du point géographique comprise entre -90 et 90.
            longitude: Longitude du point géographique comprise entre -180 et 180.
            date_debut: Date de début au format ISO `AAAA-MM-JJ`.
            date_fin: Date de fin au format ISO `AAAA-MM-JJ`.
            modele: Identifiant du modèle climatique Open-Meteo.

        Returns:
            Un dictionnaire contenant deux listes alignées :
            `{"date": [...], "t_min": [...]}`.

        Raises:
            ValueError: Si les coordonnées, les dates ou le modèle sont invalides.
            OpenMeteoError: Si l'API ne renvoie pas de données exploitables.
        """
        if not (-90 <= latitude <= 90) or not (-180 <= longitude <= 180):
            raise ValueError(
                "Coordonnées géographiques invalides (latitude ou longitude hors bornes)."
            )

        try:
            debut_iso = date.fromisoformat(date_debut)
            fin_iso = date.fromisoformat(date_fin)
        except ValueError as exc:
            raise ValueError(
                "Les dates doivent respecter le format ISO valide 'AAAA-MM-JJ'."
            ) from exc

        if debut_iso > fin_iso:
            raise ValueError(
                "La date de début doit être antérieure ou égale à la date de fin."
            )

        if not modele or not modele.strip():
            raise ValueError("Le nom du modèle climatique ne peut pas être vide.")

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

    def recuperer_tmax(    
        self,
        latitude: float,
        longitude: float,
        date_debut: str,
        date_fin: str,
        modele: str = "MRI_AGCM3_2_S",
    ) -> dict[str, list[Any]]:
        """Récupère les températures maximales journalières pour un point et une période.

        Args:
            latitude: Latitude du point géographique comprise entre -90 et 90.
            longitude: Longitude du point géographique comprise entre -180 et 180.
            date_debut: Date de début au format ISO `AAAA-MM-JJ`.
            date_fin: Date de fin au format ISO `AAAA-MM-JJ`.
            modele: Identifiant du modèle climatique Open-Meteo.

        Returns:
            Un dictionnaire contenant deux listes alignées :
            `{"date": [...], "t_max": [...]}`.

        Raises:
            ValueError: Si les coordonnées, les dates ou le modèle sont invalides.
            OpenMeteoError: Si l'API ne renvoie pas de données exploitables.
        """
        if not (-90 <= latitude <= 90) or not (-180 <= longitude <= 180):
            raise ValueError("Coordonnées géographiques invalides (latitude ou longitude hors bornes).")

        try:
            debut_iso = date.fromisoformat(date_debut)
            fin_iso = date.fromisoformat(date_fin)
        except ValueError as exc:
            raise ValueError("Les dates doivent respecter le format ISO valide 'AAAA-MM-JJ'.") from exc

        if debut_iso > fin_iso:
            raise ValueError("La date de début doit être antérieure ou égale à la date de fin.")

        if not modele or not modele.strip():
            raise ValueError("Le nom du modèle climatique ne peut pas être vide.")

        params = {
            "latitude": latitude,
            "longitude": longitude,
            "start_date": date_debut,
            "end_date": date_fin,
            "models": modele,
            "daily": "temperature_2m_max",
        }

        donnees = self.requete(params)
        daily = donnees.get("daily")
        if not isinstance(daily, dict) or not daily.get("time"):
            raise OpenMeteoError("Aucune donnée journalière retournée (vérifier le modèle ou la période).")

        dates = daily["time"]
        t_max = daily["temperature_2m_max"]

        return {"date": dates, "t_max": t_max}

    def recuperer_tmoy(
        self,
        latitude: float,
        longitude: float,
        date_debut: str,
        date_fin: str,
        modele: str = "MRI_AGCM3_2_S",
    ) -> dict[str, list[Any]]:
        """Récupère les températures moyennes journalières.

        Returns:
            Un dictionnaire `{"date": [...], "t_moy": [...]}`.

        Raises:
            ValueError: Si les coordonnées, les dates ou le modèle sont invalides.
            OpenMeteoError: Si l'API ne renvoie pas de données exploitables.
        """
        if not (-90 <= latitude <= 90) or not (-180 <= longitude <= 180):
            raise ValueError("Coordonnées géographiques invalides.")

        try:
            debut_iso = date.fromisoformat(date_debut)
            fin_iso = date.fromisoformat(date_fin)
        except ValueError as exc:
            raise ValueError("Les dates doivent être au format 'AAAA-MM-JJ'.") from exc

        if debut_iso > fin_iso:
            raise ValueError("La date de début doit précéder la date de fin.")

        if not modele or not modele.strip():
            raise ValueError("Le nom du modèle climatique ne peut pas être vide.")

        donnees = self.requete({
            "latitude": latitude,
            "longitude": longitude,
            "start_date": date_debut,
            "end_date": date_fin,
            "models": modele,
            "daily": "temperature_2m_mean",
        })
        daily = donnees.get("daily")
        if not isinstance(daily, dict) or not daily.get("time"):
            raise OpenMeteoError("Aucune donnée journalière retournée.")

        dates = daily["time"]
        t_moy = daily.get("temperature_2m_mean", [])
        if len(dates) != len(t_moy):
            raise OpenMeteoError("Le nombre de dates diffère des températures.")

        return {"date": dates, "t_moy": t_moy}
        
    def recuperer_eau(
        self,
        latitude: float,
        longitude: float,
        date_debut: str,
        date_fin: str,
        modele: str = "MRI_AGCM3_2_S",
    ) -> dict[str, list[Any]]:
        """Récupère l'ET₀ FAO-56 et les précipitations journalières (en mm).

        Returns:
            Un dictionnaire `{"date": [...], "et0": [...], "precip": [...]}`.

        Raises:
            ValueError: Si les coordonnées, les dates ou le modèle sont invalides.
            OpenMeteoError: Si l'API ne renvoie pas de données exploitables.
        """
        if not (-90 <= latitude <= 90) or not (-180 <= longitude <= 180):
            raise ValueError("Coordonnées géographiques invalides.")

        try:
            debut_iso = date.fromisoformat(date_debut)
            fin_iso = date.fromisoformat(date_fin)
        except ValueError as exc:
            raise ValueError("Les dates doivent être au format 'AAAA-MM-JJ'.") from exc

        if debut_iso > fin_iso:
            raise ValueError("La date de début doit précéder la date de fin.")

        if not modele or not modele.strip():
            raise ValueError("Le nom du modèle climatique ne peut pas être vide.")

        donnees = self.requete({
            "latitude": latitude,
            "longitude": longitude,
            "start_date": date_debut,
            "end_date": date_fin,
            "models": modele,
            "daily": "et0_fao_evapotranspiration,precipitation_sum",
        })
        daily = donnees.get("daily")
        if not isinstance(daily, dict) or not daily.get("time"):
            raise OpenMeteoError("Aucune donnée journalière retournée.")

        dates = daily["time"]
        et0 = daily.get("et0_fao_evapotranspiration", [])
        precip = daily.get("precipitation_sum", [])
        if len(dates) != len(et0) or len(dates) != len(precip):
            raise OpenMeteoError(
                "Données incohérentes : le nombre de dates diffère de l'ET₀ ou des précipitations."
            )

        return {"date": dates, "et0": et0, "precip": precip}

if __name__ == "__main__":
    client = OpenMeteoClient()
    mode = "serveurs dédiés (clé API)" if client.api_key else "API publique"
    print(f"Mode : {mode}")

    try:
        resultat = client.recuperer_tmin(43.60, 1.44, "2019-01-01", "2019-12-31")
        resultat_tmax = client.recuperer_tmax(43.60, 1.44, "2019-01-01", "2019-12-31")
        print(
            f"Jours récupérés : {len(resultat['date'])} | "
            f"Exemple : {resultat['date'][0]} -> {resultat['t_min'][0]} °C"
        )
        print(
            f"Jours récupérés : {len(resultat_tmax['date'])} | "
            f"Exemple : {resultat_tmax['date'][0]} -> {resultat_tmax['t_max'][0]} °C"
        )
    except (OpenMeteoError, ValueError) as erreur:
        print(f"Échec de la récupération : {erreur}")