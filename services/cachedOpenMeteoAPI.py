import json
import time
from openMeteoAPI import OpenMeteoClient, OpenMeteoError

class CachedOpenMeteoClient:
    """Enveloppe un OpenMeteoClient pour y ajouter un cache mémoire avec durée de vie."""
    def __init__(self, client_sous_jacent, duree_vie_seconde=300):
        """Prépare l'enveloppe autour d'un client existant.
        Args:
            client_sous_jacent : client à envelopper. Il doit fournir les méthodes => `requete` et `recuperer_tmin`.
            duree_vie_seconde  : durée pendant laquelle une réponse reste valide en mémoire (300 s = 5 minutes par défaut).
        """
        if not hasattr(client_sous_jacent, "requete") or not hasattr(client_sous_jacent, "recuperer_tmin"):
            # TypeError : Si le client ne fournit pas les méthodes attendues.
            raise TypeError("Le client sous-jacent doit exposer les méthodes 'requete' et 'recuperer_tmin'.")
        
        if duree_vie_seconde <= 0:
            # ValueError : si la durée de vie n'est pas strictement positive.
            raise ValueError("La durée de vie du cache doit être strictement positive.")

        self._client = client_sous_jacent  # l'objet « décoré »
        self._duree = duree_vie_seconde
        self._memoire = {}  # {cle: (valeur, horodatage)}

    def __getattr__(self, nom):
        """Délègue au client sous-jacent tout ce qui n'est pas défini dans cette classe."""
        return getattr(self._client, nom)

    # ------------------------------------------------------------------
    # Mécanique du cache
    # ------------------------------------------------------------------

    def _est_valide(self, cle):
        """Indique si la clé est en mémoire ET n'a pas dépassé sa durée de vie."""
        if cle not in self._memoire:
            return False
        _, horodatage = self._memoire[cle]
        # time.time() = secondes écoulées depuis 1970 ; la différence donne l'âge de l'entrée
        return time.time() - horodatage <= self._duree

    def _lire_ou_calculer(self, cle, produire, rafraichir=False):
        """Retourne la valeur en cache si elle est valide, sinon la calcule et la mémorise.
        Args:
            cle        : identifiant de la requête (doit être hashable, ex. un tuple).
            produire   : fonction sans argument qui obtient la vraie valeur (appelée seulement si le cache ne peut pas répondre).
            rafraichir : si True, ignore le cache et force un nouveau calcul.
        """
        if not rafraichir and self._est_valide(cle):
            valeur, _ = self._memoire[cle]
            return valeur

        resultat = produire()
        self._memoire[cle] = (resultat, time.time())  # on note l'heure du stockage
        return resultat

    def vider_cache(self):
        """Supprime toutes les entrées de la mémoire."""
        self._memoire.clear()

    def _cle_requete(self, params, base_url=None):
        """Construit la clé de cache d'une requête générique.
        Returns:
            Un tuple ("requete", url, paramètres_en_texte).
        """
        if not isinstance(params, dict):
            raise TypeError("Le paramètre 'params' doit être un dictionnaire.")

        url = base_url or self._client.BASE_URL
        try:
            params_texte = json.dumps(params, sort_keys=True)

        except (TypeError, ValueError) as exc:
            raise TypeError("Les paramètres de la requête doivent être sérialisables en JSON.") from exc

        return ("requete", url, params_texte)

    # ------------------------------------------------------------------
    # Méthodes de l'interface du client (mêmes noms que OpenMeteoClient)
    # ------------------------------------------------------------------

    def est_en_cache(self, params, base_url=None):
        """Indique si la réponse est déjà disponible sans appel réseau.
        Returns:
            True si elle est en mémoire, False sinon.
        """
        cle = self._cle_requete(params, base_url)
        if self._est_valide(cle):
            return True
        # Pas en mémoire : on regarde si le cache du client sous-jacent l'a
        return self._client.est_en_cache(params, base_url)

    def requete(self, params, base_url=None, rafraichir=False):
        """Exécute une requête API générique, avec cache mémoire.
        Args:
            params     : paramètres de la requête (dictionnaire).
            base_url   : URL de l'API.
            rafraichir : si True, ignore le cache mémoire et refait l'appel.
        Returns:
            La réponse JSON de l'API (dictionnaire).
        """
        cle = self._cle_requete(params, base_url)
        return self._lire_ou_calculer(
            cle,
            lambda: self._client.requete(params, base_url),  # appelé seulement si nécessaire
            rafraichir=rafraichir,
        )

    def recuperer_tmin(self, latitude, longitude, date_debut, date_fin, modele="MRI_AGCM3_2_S", rafraichir=False):
        """Récupère les températures minimales journalières, avec cache mémoire.
        Returns:
            {"date": [...], "t_min": [...]} : deux listes de même longueur.
        """
        # La clé reprend tous les arguments qui influencent le résultat
        cle = ("recuperer_tmin", latitude, longitude, date_debut, date_fin, modele)
        return self._lire_ou_calculer(
            cle,
            lambda: self._client.recuperer_tmin(latitude, longitude, date_debut, date_fin, modele=modele),
            rafraichir=rafraichir,
        )

# Test du cache
if __name__ == "__main__":
    client = CachedOpenMeteoClient(OpenMeteoClient(), duree_vie_seconde=300)

    try:
        # 1er appel : appel sans cache (plus lent)
        debut = time.time()
        client.recuperer_tmin(43.60, 1.44, "2019-01-01", "2019-12-31")
        duree_1 = time.time() - debut

        # 2e appel : appel avec cache (quasi instantané)
        debut = time.time()
        donnees = client.recuperer_tmin(43.60, 1.44, "2019-01-01", "2019-12-31")
        duree_2 = time.time() - debut

        print(f"Jours récupérés : {len(donnees['date'])}")
        print(f"1er appel : {duree_1:.4f}s | 2e appel (cache mémoire) : {duree_2:.6f}s")
    except (OpenMeteoError, ValueError, TypeError) as erreur:
        print(f"Erreur : {erreur}")