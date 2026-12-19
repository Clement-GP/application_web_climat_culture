# -*- coding: utf-8 -*-
"""Tests unitaires pour le décorateur de cache `services/cachedOpenMeteoAPI.py`."""

from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch

RACINE_PROJET = Path(__file__).resolve().parent.parent
if str(RACINE_PROJET) not in sys.path:
    sys.path.insert(0, str(RACINE_PROJET))

from services.cachedOpenMeteoAPI import CachedOpenMeteoClient
from services.openMeteoAPI import OpenMeteoClient, OpenMeteoError


class TestCachedOpenMeteoClient(unittest.TestCase):
    """Vérifie le patron Décorateur et la gestion du cache mémoire avec TTL."""

    def setUp(self) -> None:
        """Prépare un client sous-jacent simulé et son décorateur avant chaque test."""
        self.client_brut = MagicMock(spec=OpenMeteoClient)
        self.client_brut.BASE_URL = OpenMeteoClient.BASE_URL
        self.client_brut.timeout = 30
        self.cache_client = CachedOpenMeteoClient(
            self.client_brut, duree_vie_seconde=300
        )

    def test_validation_constructeur(self) -> None:
        """Vérifie les contrôles de type et de durée de vie à l'instanciation."""
        with self.assertRaises(TypeError):
            CachedOpenMeteoClient(object())
        with self.assertRaises(ValueError):
            CachedOpenMeteoClient(self.client_brut, duree_vie_seconde=0)
        with self.assertRaises(ValueError):
            CachedOpenMeteoClient(self.client_brut, duree_vie_seconde=-10)

    def test_principe_substitution_et_delegation(self) -> None:
        """Vérifie la délégation d'attributs et la chaînabilité de décorateurs."""
        self.assertEqual(self.cache_client.BASE_URL, OpenMeteoClient.BASE_URL)
        self.assertEqual(self.cache_client.timeout, 30)

        double_cache = CachedOpenMeteoClient(self.cache_client, duree_vie_seconde=60)
        self.client_brut.requete.return_value = {"valeur": 42}

        self.assertEqual(double_cache.requete({"a": 1}), {"valeur": 42})
        self.assertEqual(double_cache.requete({"a": 1}), {"valeur": 42})
        self.assertEqual(self.client_brut.requete.call_count, 1)

    def test_cache_sur_requete_evite_appels_doubles(self) -> None:
        """Vérifie que deux appels identiques à `requete` ne font qu'un appel réseau."""
        self.client_brut.requete.return_value = {"daily": [1, 2, 3]}
        params = {"latitude": 43.6, "longitude": 1.44}

        self.assertFalse(self.cache_client.est_en_cache(params))
        res_1 = self.cache_client.requete(params)
        self.assertTrue(self.cache_client.est_en_cache(params))
        res_2 = self.cache_client.requete(params)

        self.assertEqual(res_1, res_2)
        self.assertEqual(self.client_brut.requete.call_count, 1)
        self.assertEqual(len(self.cache_client), 1)

    def test_ordre_cles_dictionnaire_meme_entree_cache(self) -> None:
        """Vérifie que l'ordre des clés dans `params` produit la même clé de cache."""
        self.client_brut.requete.return_value = {"ok": True}

        self.cache_client.requete({"a": 1, "b": 2})
        self.cache_client.requete({"b": 2, "a": 1})

        self.assertEqual(self.client_brut.requete.call_count, 1)

    def test_cache_sur_recuperer_tmin(self) -> None:
        """Vérifie la mémorisation des séries `recuperer_tmin` et la séparation des clés."""
        self.client_brut.recuperer_tmin.return_value = {
            "date": ["2019-01-01"],
            "t_min": [4.5],
        }

        res_1 = self.cache_client.recuperer_tmin(43.60, 1.44, "2019-01-01", "2019-01-31")
        res_2 = self.cache_client.recuperer_tmin(43.60, 1.44, "2019-01-01", "2019-01-31")
        self.cache_client.recuperer_tmin(
            43.60, 1.44, "2019-01-01", "2019-01-31", modele="EC_Earth3P_HR"
        )

        self.assertEqual(res_1, res_2)
        self.assertEqual(self.client_brut.recuperer_tmin.call_count, 2)
        self.assertEqual(len(self.cache_client), 2)

    @patch("services.cachedOpenMeteoAPI.time.time")
    def test_expiration_ttl_renouvelle_donnees(self, mock_time: MagicMock) -> None:
        """Vérifie qu'une entrée expirée déclenche un nouvel appel au client sous-jacent."""
        self.client_brut.requete.side_effect = [{"version": 1}, {"version": 2}]
        params = {"latitude": 43.6}

        mock_time.return_value = 1000.0
        self.assertEqual(self.cache_client.requete(params), {"version": 1})

        mock_time.return_value = 1299.0
        self.assertTrue(self.cache_client.est_en_cache(params))
        self.assertEqual(self.cache_client.requete(params), {"version": 1})
        self.assertEqual(self.client_brut.requete.call_count, 1)

        mock_time.return_value = 1301.0
        self.assertFalse(self.cache_client.est_en_cache(params))
        self.assertEqual(self.cache_client.requete(params), {"version": 2})
        self.assertEqual(self.client_brut.requete.call_count, 2)

    def test_rafraichir_force_appel_et_met_a_jour_cache(self) -> None:
        """Vérifie que `rafraichir=True` contourne le cache et actualise la valeur."""
        self.client_brut.recuperer_tmin.side_effect = [
            {"date": ["2019-01-01"], "t_min": [1.0]},
            {"date": ["2019-01-01"], "t_min": [2.5]},
        ]

        premier = self.cache_client.recuperer_tmin(43.6, 1.44, "2019-01-01", "2019-01-01")
        rafraichi = self.cache_client.recuperer_tmin(
            43.6, 1.44, "2019-01-01", "2019-01-01", rafraichir=True
        )
        depuis_cache = self.cache_client.recuperer_tmin(
            43.6, 1.44, "2019-01-01", "2019-01-01"
        )

        self.assertEqual(premier["t_min"], [1.0])
        self.assertEqual(rafraichi["t_min"], [2.5])
        self.assertEqual(depuis_cache["t_min"], [2.5])
        self.assertEqual(self.client_brut.recuperer_tmin.call_count, 2)

    @patch("services.cachedOpenMeteoAPI.time.time")
    def test_vider_cache_et_purger_expires(self, mock_time: MagicMock) -> None:
        """Vérifie la purge ciblée des entrées expirées et le vidage complet."""
        self.client_brut.requete.return_value = {"ok": True}

        mock_time.return_value = 100.0
        self.cache_client.requete({"id": 1})

        mock_time.return_value = 350.0
        self.cache_client.requete({"id": 2})

        mock_time.return_value = 450.0
        supprimes = self.cache_client.purger_expires()
        self.assertEqual(supprimes, 1)
        self.assertEqual(len(self.cache_client), 1)
        self.assertTrue(self.cache_client.est_en_cache({"id": 2}))

        self.cache_client.vider_cache()
        self.assertEqual(len(self.cache_client), 0)

    def test_erreur_api_non_mise_en_cache(self) -> None:
        """Vérifie qu'une exception levée par le client sous-jacent n'est pas mémorisée."""
        self.client_brut.requete.side_effect = [
            OpenMeteoError("Erreur temporaire"),
            {"ok": True},
        ]
        params = {"latitude": 43.6}

        with self.assertRaises(OpenMeteoError):
            self.cache_client.requete(params)

        self.assertFalse(self.cache_client.est_en_cache(params))
        self.assertEqual(self.cache_client.requete(params), {"ok": True})

    def test_cache_separe_archive_et_modele(self) -> None:
        """Vérifie que `archive=True` et `archive=False` ont des clés de cache distinctes."""
        self.client_brut.recuperer_tmin.side_effect = [
            {"date": ["2019-01-01"], "t_min": [1.0]},
            {"date": ["2019-01-01"], "t_min": [2.0]},
        ]

        res_modele = self.cache_client.recuperer_tmin(
            43.60, 1.44, "2019-01-01", "2019-01-01", archive=False
        )
        res_archive = self.cache_client.recuperer_tmin(
            43.60, 1.44, "2019-01-01", "2019-01-01", archive=True
        )
        res_modele_cache = self.cache_client.recuperer_tmin(
            43.60, 1.44, "2019-01-01", "2019-01-01", archive=False
        )

        self.assertEqual(res_modele["t_min"], [1.0])
        self.assertEqual(res_archive["t_min"], [2.0])
        self.assertEqual(res_modele_cache["t_min"], [1.0])
        self.assertEqual(self.client_brut.recuperer_tmin.call_count, 2)
        self.assertEqual(len(self.cache_client), 2)

    def test_cache_sur_tmax_tmoy_eau(self) -> None:
        """Vérifie la mise en cache de `recuperer_tmax`, `recuperer_tmoy` et `recuperer_eau`."""
        self.client_brut.recuperer_tmax.return_value = {
            "date": ["2019-01-01"],
            "t_max": [14.0],
        }
        self.client_brut.recuperer_tmoy.return_value = {
            "date": ["2019-01-01"],
            "t_moy": [9.0],
        }
        self.client_brut.recuperer_eau.return_value = {
            "date": ["2019-01-01"],
            "precip": [3.5],
        }

        for methode in ("recuperer_tmax", "recuperer_tmoy", "recuperer_eau"):
            fn = getattr(self.cache_client, methode)
            res_1 = fn(43.60, 1.44, "2019-01-01", "2019-01-01")
            res_2 = fn(43.60, 1.44, "2019-01-01", "2019-01-01")
            self.assertEqual(res_1, res_2)
            self.assertEqual(getattr(self.client_brut, methode).call_count, 1)

        self.assertEqual(len(self.cache_client), 3)


if __name__ == "__main__":
    unittest.main()