# -*- coding: utf-8 -*-
"""Tests unitaires pour le client sans cache `services/openMeteoAPI.py`."""

import io
import json
import os
from pathlib import Path
import sys
import tempfile
from typing import Any
import unittest
from unittest.mock import MagicMock, patch
import urllib.error
import warnings

RACINE_PROJET = Path(__file__).resolve().parent.parent
if str(RACINE_PROJET) not in sys.path:
    sys.path.insert(0, str(RACINE_PROJET))

from services.openMeteoAPI import OpenMeteoClient, OpenMeteoError


def _creer_reponse_http(payload: Any) -> MagicMock:
    """Construit un gestionnaire de contexte simulant `urllib.request.urlopen`.

    Args:
        payload: Donnée Python à sérialiser en JSON dans le flux simulé.

    Returns:
        Un objet mock compatible avec l'instruction `with`.
    """
    reponse = MagicMock()
    reponse.read.return_value = json.dumps(payload).encode("utf-8")
    reponse.__enter__.return_value = reponse
    reponse.__exit__.return_value = False
    return reponse


class TestOpenMeteoClient(unittest.TestCase):
    """Vérifie le comportement du client HTTP `OpenMeteoClient` dépourvu de cache."""

    def test_absence_de_cache_sur_le_client(self) -> None:
        """Vérifie qu'aucun attribut ni méthode de cache n'existe sur `OpenMeteoClient`."""
        client = OpenMeteoClient(api_key="cle-test", timeout=10)
        for attribut_cache in (
            "cache_dir",
            "est_en_cache",
            "_chemin_cache",
            "_lire_cache",
            "_ecrire_cache",
        ):
            self.assertFalse(
                hasattr(client, attribut_cache),
                f"L'attribut/méthode de cache '{attribut_cache}' ne devrait plus exister.",
            )

    def test_initialisation_timeout_invalide(self) -> None:
        """Vérifie qu'un timeout nul ou négatif lève une `ValueError`."""
        with self.assertRaises(ValueError):
            OpenMeteoClient(timeout=0)
        with self.assertRaises(ValueError):
            OpenMeteoClient(timeout=-5)

    def test_chargement_cle_depuis_fichier_env(self) -> None:
        """Vérifie la lecture de `OPENMETEO_API_KEY` depuis un fichier `.env`."""
        with tempfile.TemporaryDirectory() as tmpdir:
            chemin_env = os.path.join(tmpdir, ".env")
            with open(chemin_env, "w", encoding="utf-8") as fichier:
                fichier.write('# Commentaire\nOPENMETEO_API_KEY="ma_cle_secrete"\n')

            with patch.dict(os.environ, {}, clear=True):
                client = OpenMeteoClient(env_path=chemin_env)
                self.assertEqual(client.api_key, "ma_cle_secrete")

    @patch("urllib.request.urlopen")
    def test_requete_sans_cache_appelle_toujours_reseau(
        self, mock_urlopen: MagicMock
    ) -> None:
        """Vérifie que deux requêtes identiques déclenchent bien deux appels réseau."""
        mock_urlopen.side_effect = [
            _creer_reponse_http({"ok": 1}),
            _creer_reponse_http({"ok": 1}),
        ]
        client = OpenMeteoClient(api_key=None, env_path="inexistant.env")
        params = {"latitude": 43.6, "longitude": 1.44}

        res_1 = client.requete(params)
        res_2 = client.requete(params)

        self.assertEqual(res_1, {"ok": 1})
        self.assertEqual(res_2, {"ok": 1})
        self.assertEqual(mock_urlopen.call_count, 2)

    @patch("urllib.request.urlopen")
    def test_requete_avec_cle_api_utilise_sous_domaine_customer(
        self, mock_urlopen: MagicMock
    ) -> None:
        """Vérifie l'ajout de `apikey` et du préfixe `customer-` en mode authentifié."""
        mock_urlopen.return_value = _creer_reponse_http({"status": "ok"})
        client = OpenMeteoClient(api_key="ABC123")

        client.requete({"latitude": 48.85})

        url_appelee = mock_urlopen.call_args[0][0]
        self.assertTrue(
            url_appelee.startswith("https://customer-climate-api.open-meteo.com")
        )
        self.assertIn("apikey=ABC123", url_appelee)

    @patch("urllib.request.urlopen")
    def test_bascule_acces_gratuit_si_cle_api_refusee(
        self, mock_urlopen: MagicMock
    ) -> None:
        """Vérifie le repli automatique vers l'API publique si la clé est rejetée."""
        corps_erreur = io.BytesIO(b'{"reason": "Invalid API key"}')
        erreur_401 = urllib.error.HTTPError(
            url="https://customer-climate-api.open-meteo.com",
            code=401,
            msg="Unauthorized",
            hdrs=None,  # type: ignore[arg-type]
            fp=corps_erreur,
        )
        mock_urlopen.side_effect = [
            erreur_401,
            _creer_reponse_http({"fallback": True}),
        ]
        client = OpenMeteoClient(api_key="CLE_INVALIDE")

        with warnings.catch_warnings(record=True) as alertes:
            warnings.simplefilter("always")
            resultat = client.requete({"latitude": 43.6})

        self.assertEqual(resultat, {"fallback": True})
        self.assertIsNone(client.api_key)
        self.assertEqual(len(alertes), 1)
        self.assertEqual(mock_urlopen.call_count, 2)

    @patch("time.sleep")
    @patch("urllib.request.urlopen")
    def test_retry_sur_http_429_puis_echec(
        self, mock_urlopen: MagicMock, mock_sleep: MagicMock
    ) -> None:
        """Vérifie les tentatives répétées sur HTTP 429 et l'exception finale."""
        erreur_429 = urllib.error.HTTPError(
            url="https://climate-api.open-meteo.com",
            code=429,
            msg="Too Many Requests",
            hdrs=None,  # type: ignore[arg-type]
            fp=io.BytesIO(b""),
        )
        mock_urlopen.side_effect = erreur_429
        client = OpenMeteoClient(api_key=None, env_path="inexistant.env")

        with self.assertRaises(OpenMeteoError):
            client.requete({"latitude": 43.6})

        self.assertEqual(mock_urlopen.call_count, len(OpenMeteoClient.DELAIS_RETRY))
        self.assertEqual(mock_sleep.call_count, len(OpenMeteoClient.DELAIS_RETRY) - 1)

    @patch("urllib.request.urlopen")
    def test_recuperer_tmin_nominal(self, mock_urlopen: MagicMock) -> None:
        """Vérifie l'extraction des dates et températures minimales journalières."""
        mock_urlopen.return_value = _creer_reponse_http(
            {
                "daily": {
                    "time": ["2019-01-01", "2019-01-02"],
                    "temperature_2m_min": [2.4, 3.1],
                }
            }
        )
        client = OpenMeteoClient(api_key=None, env_path="inexistant.env")

        resultat = client.recuperer_tmin(43.60, 1.44, "2019-01-01", "2019-01-02")

        self.assertEqual(
            resultat,
            {"date": ["2019-01-01", "2019-01-02"], "t_min": [2.4, 3.1]},
        )

    def test_recuperer_tmin_validations(self) -> None:
        """Vérifie le rejet des coordonnées, dates ou modèles invalides."""
        client = OpenMeteoClient(api_key=None, env_path="inexistant.env")

        with self.assertRaises(ValueError):
            client.recuperer_tmin(95.0, 1.44, "2019-01-01", "2019-01-02")
        with self.assertRaises(ValueError):
            client.recuperer_tmin(43.60, 190.0, "2019-01-01", "2019-01-02")
        with self.assertRaises(ValueError):
            client.recuperer_tmin(43.60, 1.44, "2019-01-10", "2019-01-02")
        with self.assertRaises(ValueError):
            client.recuperer_tmin(43.60, 1.44, "2019-02-30", "2019-03-01")
        with self.assertRaises(ValueError):
            client.recuperer_tmin(43.60, 1.44, "2019-01-01", "2019-01-02", modele="   ")

    @patch("urllib.request.urlopen")
    def test_recuperer_series_archive_et_modele_par_defaut(
        self, mock_urlopen: MagicMock
    ) -> None:
        """Vérifie le choix de l'URL et du modèle par défaut selon `archive`."""
        mock_urlopen.side_effect = [
            _creer_reponse_http(
                {"daily": {"time": ["2019-01-01"], "temperature_2m_min": [1.5]}}
            ),
            _creer_reponse_http(
                {"daily": {"time": ["2019-01-01"], "temperature_2m_min": [2.0]}}
            ),
        ]
        client = OpenMeteoClient(api_key=None, env_path="inexistant.env")

        client.recuperer_tmin(43.60, 1.44, "2019-01-01", "2019-01-01", archive=False)
        client.recuperer_tmin(43.60, 1.44, "2019-01-01", "2019-01-01", archive=True)

        url_modele = mock_urlopen.call_args_list[0][0][0]
        url_archive = mock_urlopen.call_args_list[1][0][0]
        self.assertTrue(url_modele.startswith(OpenMeteoClient.BASE_URL))
        self.assertIn(f"models={OpenMeteoClient.MODELE_CLIMAT}", url_modele)
        self.assertTrue(url_archive.startswith(OpenMeteoClient.ARCHIVE_URL))
        self.assertIn(f"models={OpenMeteoClient.MODELE_ARCHIVE}", url_archive)

    @patch("urllib.request.urlopen")
    def test_recuperer_tmax_tmoy_eau_nominaux(self, mock_urlopen: MagicMock) -> None:
        """Vérifie l'extraction de `t_max`, `t_moy` et `precip`."""
        mock_urlopen.side_effect = [
            _creer_reponse_http(
                {"daily": {"time": ["2019-01-01"], "temperature_2m_max": [12.3]}}
            ),
            _creer_reponse_http(
                {"daily": {"time": ["2019-01-01"], "temperature_2m_mean": [7.5]}}
            ),
            _creer_reponse_http(
                {"daily": {"time": ["2019-01-01"], "precipitation_sum": [4.2]}}
            ),
        ]
        client = OpenMeteoClient(api_key=None, env_path="inexistant.env")

        self.assertEqual(
            client.recuperer_tmax(43.60, 1.44, "2019-01-01", "2019-01-01"),
            {"date": ["2019-01-01"], "t_max": [12.3]},
        )
        self.assertEqual(
            client.recuperer_tmoy(43.60, 1.44, "2019-01-01", "2019-01-01"),
            {"date": ["2019-01-01"], "t_moy": [7.5]},
        )
        self.assertEqual(
            client.recuperer_eau(43.60, 1.44, "2019-01-01", "2019-01-01"),
            {"date": ["2019-01-01"], "precip": [4.2]},
        )

    def test_recuperer_archive_refuse_date_future(self) -> None:
        """Vérifie qu'une date future est rejetée en mode archive."""
        client = OpenMeteoClient(api_key=None, env_path="inexistant.env")
        with self.assertRaises(ValueError):
            client.recuperer_tmin(43.60, 1.44, "2099-01-01", "2099-01-02", archive=True)


if __name__ == "__main__":
    unittest.main()