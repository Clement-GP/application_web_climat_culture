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
 
    def __init__(self, client_sous_jacent: Any, duree_vie_seconde: float = 300) -> None:
        """Initialise le cache autour d'un client Open-Meteo.
 
        Raises:
            TypeError: Si le client n'expose pas l'interface attendue.
            ValueError: Si la durée de vie n'est pas strictement positive.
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
        """Délègue les attributs non redéfinis au client sous-jacent."""
        return getattr(self._client, nom)
 
    def __len__(self) -> int:
        """Nombre d'entrées présentes dans le cache."""
        return len(self._memoire)
 
    def _lire_ou_calculer(
        self, cle: Hashable, produire: Callable[[], Any], rafraichir: bool = False
    ) -> Any:
        """Lit une valeur valide en cache, sinon exécute `produire()` et la mémorise."""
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
        """Construit une clé déterministe pour une requête générique."""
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
 
    def est_en_cache(self, params: dict[str, Any], base_url: str | None = None) -> bool:
        """Indique si une réponse non expirée est en mémoire (purge la périmée)."""
        cle = self._cle_requete(params, base_url)
        if cle not in self._memoire:
            return False
 
        _, horodatage = self._memoire[cle]
        if time.time() - horodatage <= self._duree:
            return True
 
        del self._memoire[cle]
        return False
 
    def vider_cache(self) -> None:
        """Efface toutes les entrées du cache."""
        self._memoire.clear()
 
    def purger_expires(self) -> int:
        """Supprime les entrées expirées et retourne leur nombre."""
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
        """Exécute une requête API en utilisant le cache si possible."""
        return self._lire_ou_calculer(
            self._cle_requete(params, base_url),
            lambda: self._client.requete(params, base_url),
            rafraichir=rafraichir,
        )
 
    def _recuperer_avec_cache(
        self,
        methode: str,
        latitude: float,
        longitude: float,
        date_debut: str,
        date_fin: str,
        modele: str | None,
        rafraichir: bool,
        archive: bool,
    ) -> dict[str, list[Any]]:
        """Appelle la méthode du client, avec `modele` et `archive` dans la clé."""
        cle = (
            methode, float(latitude), float(longitude),
            date_debut, date_fin, modele, archive,
        )
        return self._lire_ou_calculer(
            cle,
            lambda: getattr(self._client, methode)(
                latitude, longitude, date_debut, date_fin,
                modele=modele, archive=archive,
            ),
            rafraichir=rafraichir,
        )
 
    def recuperer_tmin(
        self,
        latitude: float,
        longitude: float,
        date_debut: str,
        date_fin: str,
        modele: str | None = None,
        rafraichir: bool = False,
        archive: bool = False,
    ) -> dict[str, list[Any]]:
        """Températures minimales journalières avec cache : `{"date": [...], "t_min": [...]}`."""
        return self._recuperer_avec_cache(
            "recuperer_tmin", latitude, longitude, date_debut, date_fin,
            modele, rafraichir, archive,
        )
 
    def recuperer_tmax(
        self,
        latitude: float,
        longitude: float,
        date_debut: str,
        date_fin: str,
        modele: str | None = None,
        rafraichir: bool = False,
        archive: bool = False,
    ) -> dict[str, list[Any]]:
        """Températures maximales journalières avec cache : `{"date": [...], "t_max": [...]}`."""
        return self._recuperer_avec_cache(
            "recuperer_tmax", latitude, longitude, date_debut, date_fin,
            modele, rafraichir, archive,
        )
 
    def recuperer_tmoy(
        self,
        latitude: float,
        longitude: float,
        date_debut: str,
        date_fin: str,
        modele: str | None = None,
        rafraichir: bool = False,
        archive: bool = False,
    ) -> dict[str, list[Any]]:
        """Températures moyennes journalières avec cache : `{"date": [...], "t_moy": [...]}`."""
        return self._recuperer_avec_cache(
            "recuperer_tmoy", latitude, longitude, date_debut, date_fin,
            modele, rafraichir, archive,
        )
 
    def recuperer_eau(
        self,
        latitude: float,
        longitude: float,
        date_debut: str,
        date_fin: str,
        modele: str | None = None,
        rafraichir: bool = False,
        archive: bool = False,
    ) -> dict[str, list[Any]]:
        """Précipitations journalières avec cache : `{"date": [...], "precip": [...]}`."""
        return self._recuperer_avec_cache(
            "recuperer_eau", latitude, longitude, date_debut, date_fin,
            modele, rafraichir, archive,
        )
 
 
if __name__ == "__main__":
    client = CachedOpenMeteoClient(OpenMeteoClient(), duree_vie_seconde=300)
 
    try:
        for passage in (1, 2):
            debut = time.time()
            for nom in ("tmin", "tmax", "tmoy", "eau"):
                for archive in (False, True):
                    getattr(client, f"recuperer_{nom}")(
                        43.60, 1.44, "2019-01-01", "2019-12-31", archive=archive
                    )
            print(f"Passage {passage} : {time.time() - debut:.4f}s")
    except (OpenMeteoError, ValueError, TypeError) as erreur:
        print(f"Erreur : {erreur}")
 