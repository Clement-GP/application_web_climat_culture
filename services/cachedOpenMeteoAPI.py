# -*- coding: utf-8 -*-
"""Décorateur de mise en cache en mémoire pour le client Open-Meteo."""

import json
import time
from typing import Any, Callable, Hashable

from openMeteoAPI import OpenMeteoClient, OpenMeteoError


class CachedOpenMeteoClient:
    """Enveloppe un client OpenMeteoClient pour ajouter un cache mémoire avec durée de vie."""

    def __init__(
        self,
        client_sous_jacent: OpenMeteoClient,
        duree_vie_seconde: float = 300,
    ) -> None:
        if not hasattr(client_sous_jacent, "requete") or not hasattr(
            client_sous_jacent, "recuperer_tmin"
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

    def _lire_ou_calculer(
        self,
        cle: Hashable,
        produire: Callable[[], Any],
        rafraichir: bool = False,
    ) -> Any:
        """Retourne la valeur en cache si valide, sinon exécute et mémorise le résultat."""
        if not rafraichir and cle in self._memoire:
            valeur, horodatage = self._memoire[cle]
            if time.time() - horodatage <= self._duree:
                return valeur

        resultat = produire()
        self._memoire[cle] = (resultat, time.time())
        return resultat

    def vider_cache(self) -> None:
        """Supprime toutes les entrées stockées en mémoire."""
        self._memoire.clear()

    def _cle_requete(
        self, params: dict[str, Any], base_url: str | None = None
    ) -> tuple[str, str, str]:
        """Construit une clé immuable pour une requête générique."""
        if not isinstance(params, dict):
            raise TypeError("Le paramètre 'params' doit être un dictionnaire.")
        url_cible = base_url or self._client.BASE_URL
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
        """Vérifie si la réponse est disponible en mémoire (non expirée) ou sur disque."""
        cle = self._cle_requete(params, base_url)
        if cle in self._memoire:
            _, horodatage = self._memoire[cle]
            if time.time() - horodatage <= self._duree:
                return True
        return self._client.est_en_cache(params, base_url)

    def requete(
        self,
        params: dict[str, Any],
        base_url: str | None = None,
        rafraichir: bool = False,
    ) -> dict[str, Any]:
        """Exécute une requête API avec mise en cache en mémoire."""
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
        """Récupère les températures minimales journalières avec mise en cache."""
        cle = ("recuperer_tmin", latitude, longitude, date_debut, date_fin, modele)
        return self._lire_ou_calculer(
            cle,
            lambda: self._client.recuperer_tmin(
                latitude, longitude, date_debut, date_fin, modele=modele
            ),
            rafraichir=rafraichir,
        )


if __name__ == "__main__":
    client = CachedOpenMeteoClient(OpenMeteoClient(), duree_vie_seconde=300)

    try:
        debut = time.time()
        client.recuperer_tmin(43.60, 1.44, "2019-01-01", "2019-12-31")
        duree_1 = time.time() - debut

        debut = time.time()
        donnees = client.recuperer_tmin(43.60, 1.44, "2019-01-01", "2019-12-31")
        duree_2 = time.time() - debut

        print(f"Jours récupérés : {len(donnees['date'])}")
        print(f"1er appel : {duree_1:.4f}s | 2e appel (cache mémoire) : {duree_2:.6f}s")
    except (OpenMeteoError, ValueError, TypeError) as erreur:
        print(f"Erreur : {erreur}")
