# -*- coding: utf-8 -*-
"""Décorateur de mise en cache en mémoire pour le client Open-Meteo (patron Décorateur)."""

from collections.abc import Callable, Hashable
import json
import time
from typing import Any

try:
    from services.openMeteoAPI import OpenMeteoClient, OpenMeteoError
except ImportError:
    from openMeteoAPI import OpenMeteoClient, OpenMeteoError


class CachedOpenMeteoClient:
    """Enveloppe un client Open-Meteo pour ajouter un cache mémoire à durée de vie.

    Implémente le patron de conception Décorateur : expose la même interface que
    `OpenMeteoClient` afin de pouvoir lui être substitué de manière transparente.
    """

    def __init__(
        self,
        client_sous_jacent: Any,
        duree_vie_seconde: float = 300,
    ) -> None:
        """Initialise le décorateur de cache autour d'un client Open-Meteo.

        Args:
            client_sous_jacent: Instance exposant `requete` et `recuperer_tmin`.
            duree_vie_seconde: Durée de validité (TTL) des entrées en secondes.

        Raises:
            TypeError: Si `client_sous_jacent` n'implémente pas l'interface attendue.
            ValueError: Si `duree_vie_seconde` est inférieur ou égal à zéro.
        """
        if not callable(getattr(client_sous_jacent, "requete", None)) or not callable(
            getattr(client_sous_jacent, "recuperer_tmin", None)
        ):
            raise TypeError(
                "Le client sous-jacent doit exposer les méthodes 'requete' et 'recuperer_tmin'."
            )
        if duree_vie_seconde <= 0:
            raise ValueError("La durée de vie du cache doit être strictement positive.")

        self._client = client_sous_jacent
        self._duree = duree_vie_seconde
        self._memoire: dict[Hashable, tuple[Any, float]] = {}

    def __getattr__(self, nom: str) -> Any:
        """Délègue l'accès aux attributs non redéfinis au client sous-jacent.

        Args:
            nom: Nom de l'attribut ou de la méthode recherchée.

        Returns:
            La valeur ou méthode correspondante sur le client enveloppé.
        """
        return getattr(self._client, nom)

    def __len__(self) -> int:
        """Retourne le nombre d'entrées actuellement présentes dans le cache mémoire.

        Returns:
            Le nombre de clés enregistrées dans `self._memoire`.
        """
        return len(self._memoire)

    def _lire_ou_calculer(
        self,
        cle: Hashable,
        produire: Callable[[], Any],
        rafraichir: bool = False,
    ) -> Any:
        """Lit une valeur valide en cache ou exécute `produire()` pour la mémoriser.

        Args:
            cle: Clé immuable identifiant la requête.
            produire: Fonction sans argument produisant la donnée en cas de défaut de cache.
            rafraichir: Si `True`, ignore le cache existant et force le recalcul.

        Returns:
            La donnée issue du cache ou fraîchement calculée.
        """
        if cle in self._memoire:
            valeur, horodatage = self._memoire[cle]
            if not rafraichir and time.time() - horodatage <= self._duree:
                return valeur
            del self._memoire[cle]

        resultat = produire()
        self._memoire[cle] = (resultat, time.time())
        return resultat

    def _cle_requete(
        self, params: dict[str, Any], base_url: str | None = None
    ) -> tuple[str, str, str]:
        """Construit une clé immuable et déterministe pour une requête générique.

        Args:
            params: Dictionnaire des paramètres de la requête.
            base_url: URL d'endpoint cible (utilise `BASE_URL` par défaut).

        Returns:
            Un triplet `("requete", url_cible, params_json_tries)`.

        Raises:
            TypeError: Si `params` n'est pas un dictionnaire sérialisable en JSON.
        """
        if not isinstance(params, dict):
            raise TypeError("Le paramètre 'params' doit être un dictionnaire.")

        url_cible = base_url or getattr(
            self._client, "BASE_URL", OpenMeteoClient.BASE_URL
        )
        try:
            params_serialises = json.dumps(params, sort_keys=True)
        except (TypeError, ValueError) as exc:
            raise TypeError(
                "Les paramètres de la requête doivent être sérialisables en JSON."
            ) from exc

        return ("requete", url_cible, params_serialises)

    def est_en_cache(
        self, params: dict[str, Any], base_url: str | None = None
    ) -> bool:
        """Indique si une réponse valide (non expirée) est présente en mémoire.

        Supprime automatiquement l'entrée si elle est trouvée mais périmée.

        Args:
            params: Paramètres de la requête à vérifier.
            base_url: URL d'endpoint cible éventuelle.

        Returns:
            `True` si l'entrée est présente et encore valide, `False` sinon.

        Raises:
            TypeError: Si `params` n'est pas un dictionnaire sérialisable en JSON.
        """
        cle = self._cle_requete(params, base_url)
        if cle not in self._memoire:
            return False

        _, horodatage = self._memoire[cle]
        if time.time() - horodatage <= self._duree:
            return True

        del self._memoire[cle]
        return False

    def vider_cache(self) -> None:
        """Efface l'intégralité des entrées stockées dans le cache mémoire."""
        self._memoire.clear()

    def purger_expires(self) -> int:
        """Supprime toutes les entrées dont la durée de vie est dépassée.

        Returns:
            Le nombre d'entrées expirées supprimées.
        """
        maintenant = time.time()
        cles_expirees = [
            cle
            for cle, (_, horodatage) in self._memoire.items()
            if maintenant - horodatage > self._duree
        ]
        for cle in cles_expirees:
            del self._memoire[cle]
        return len(cles_expirees)

    def requete(
        self,
        params: dict[str, Any],
        base_url: str | None = None,
        rafraichir: bool = False,
    ) -> dict[str, Any]:
        """Exécute une requête API en utilisant le cache mémoire si disponible.

        Args:
            params: Paramètres de la requête HTTP.
            base_url: URL d'endpoint alternative (utilise `BASE_URL` par défaut).
            rafraichir: Si `True`, force un nouvel appel réseau et met à jour le cache.

        Returns:
            Le dictionnaire JSON renvoyé par l'API ou lu depuis le cache.

        Raises:
            TypeError: Si `params` n'est pas sérialisable en JSON.
            OpenMeteoError: En cas d'erreur remontée par le client sous-jacent.
        """
        cle = self._cle_requete(params, base_url)
        return self._lire_ou_calculer(
            cle,
            lambda: self._client.requete(params, base_url),
            rafraichir=rafraichir,
        )

    def recuperer_tmin(
        self,
        latitude: float,
        longitude: float,
        date_debut: str,
        date_fin: str,
        modele: str = "MRI_AGCM3_2_S",
        rafraichir: bool = False,
    ) -> dict[str, list[Any]]:
        """Récupère les températures minimales journalières avec mise en cache.

        Args:
            latitude: Latitude du point géographique comprise entre -90 et 90.
            longitude: Longitude du point géographique comprise entre -180 et 180.
            date_debut: Date de début au format ISO `AAAA-MM-JJ`.
            date_fin: Date de fin au format ISO `AAAA-MM-JJ`.
            modele: Identifiant du modèle climatique Open-Meteo.
            rafraichir: Si `True`, force un nouvel appel et actualise l'entrée en cache.

        Returns:
            Un dictionnaire `{"date": [...], "t_min": [...]}` issu du cache ou de l'API.

        Raises:
            ValueError: Si les arguments géographiques ou temporels sont invalides.
            OpenMeteoError: En cas d'erreur remontée par le client sous-jacent.
        """
        cle = (
            "recuperer_tmin",
            float(latitude),
            float(longitude),
            date_debut,
            date_fin,
            modele,
        )
        return self._lire_ou_calculer(
            cle,
            lambda: self._client.recuperer_tmin(
                latitude, longitude, date_debut, date_fin, modele=modele
            ),
            rafraichir=rafraichir,
        )

    def recuperer_tmax(
        self,
        latitude: float,
        longitude: float,
        date_debut: str,
        date_fin: str,
        modele: str = "MRI_AGCM3_2_S",
        rafraichir: bool = False,
    ) -> dict[str, list[Any]]:
        """Récupère les températures maximales journalières avec mise en cache.

        Args:
            latitude: Latitude du point géographique comprise entre -90 et 90.
            longitude: Longitude du point géographique comprise entre -180 et 180.
            date_debut: Date de début au format ISO `AAAA-MM-JJ`.
            date_fin: Date de fin au format ISO `AAAA-MM-JJ`.
            modele: Identifiant du modèle climatique Open-Meteo.
            rafraichir: Si `True`, force un nouvel appel et actualise l'entrée en cache.

        Returns:
            Un dictionnaire `{"date": [...], "t_max": [...]}` issu du cache ou de l'API.

        Raises:
            ValueError: Si les arguments géographiques ou temporels sont invalides.
            OpenMeteoError: En cas d'erreur remontée par le client sous-jacent.
        """
        cle = (
            "recuperer_tmax",
            float(latitude),
            float(longitude),
            date_debut,
            date_fin,
            modele,
        )
        return self._lire_ou_calculer(
            cle,
            lambda: self._client.recuperer_tmax(
                latitude, longitude, date_debut, date_fin, modele=modele
            ),
            rafraichir=rafraichir,
        )
        
    def recuperer_tmoy(
        self,
        latitude: float,
        longitude: float,
        date_debut: str,
        date_fin: str,
        modele: str = "MRI_AGCM3_2_S",
        rafraichir: bool = False,
    ) -> dict[str, list[Any]]:
        """Récupère les températures moyennes journalières avec mise en cache."""
        cle = ("recuperer_tmoy", float(latitude), float(longitude),
               date_debut, date_fin, modele)
        return self._lire_ou_calculer(
            cle,
            lambda: self._client.recuperer_tmoy(
                latitude, longitude, date_debut, date_fin, modele=modele
            ),
            rafraichir=rafraichir,
        )
    
    def recuperer_eau(
        self,
        latitude: float,
        longitude: float,
        date_debut: str,
        date_fin: str,
        modele: str = "MRI_AGCM3_2_S",
        rafraichir: bool = False,
    ) -> dict[str, list[Any]]:
        """Récupère l'ET₀ et les précipitations journalières avec mise en cache."""
        cle = ("recuperer_eau", float(latitude), float(longitude),
               date_debut, date_fin, modele)
        return self._lire_ou_calculer(
            cle,
            lambda: self._client.recuperer_eau(
                latitude, longitude, date_debut, date_fin, modele=modele
            ),
            rafraichir=rafraichir,
        )


if __name__ == "__main__":
    client = CachedOpenMeteoClient(OpenMeteoClient(), duree_vie_seconde=300)

    try:
        debut = time.time()
        client.recuperer_tmin(43.60, 1.44, "2019-01-01", "2019-12-31")
        client.recuperer_tmax(43.60, 1.44, "2019-01-01", "2019-12-31")
        client.recuperer_tmoy(43.60, 1.44, "2019-01-01", "2019-12-31")
        client.recuperer_eau(43.60, 1.44, "2019-01-01", "2019-12-31")
        duree_1 = time.time() - debut

        debut = time.time()
        donnees = client.recuperer_tmin(43.60, 1.44, "2019-01-01", "2019-12-31")
        donnees_max = client.recuperer_tmax(43.60, 1.44, "2019-01-01", "2019-12-31")
        donnees_moy = client.recuperer_tmoy(43.60, 1.44, "2019-01-01", "2019-12-31")
        donnees_eau = client.recuperer_eau(43.60, 1.44, "2019-01-01", "2019-12-31")
        duree_2 = time.time() - debut

        print(f"Jours récupérés : {len(donnees['date'])}")
        print(f"1er appel : {duree_1:.4f}s | 2e appel (cache mémoire) : {duree_2:.6f}s")
        print(f"Jours récupérés (tmax) : {len(donnees_max['date'])}")
        print(f"1er appel (tmax) : {duree_1:.4f}s | 2e appel (tmax, cache mémoire) : {duree_2:.6f}s")
        print(f"Jours récupérés (tmoy) : {len(donnees_moy['date'])}")
        print(f"1er appel (tmoy) : {duree_1:.4f}s | 2e appel (tmoy, cache mémoire) : {duree_2:.6f}s")
        print(f"Jours récupérés (eau) : {len(donnees_eau['date'])}")
        print(f"1er appel (eau) : {duree_1:.4f}s | 2e appel (eau, cache mémoire) : {duree_2:.6f}s")
    except (OpenMeteoError, ValueError, TypeError) as erreur:
        print(f"Erreur : {erreur}")