"""Tests unitaires de la logique métier des projections climatiques."""

from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch


ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from models import indicateurs_utils as indicateurs
from models.dimension import Fact_historique


class TestIndicateurs(unittest.TestCase):
    def test_indicateurs_annuels_gerent_seuils_annees_et_valeurs_manquantes(self):
        donnees = {
            "date": ["2024-01-01", "2024-01-02", "2024-01-03", "2025-01-01"],
            "t_min": [-5, -4, None, -5],
            "t_max": [35, 36, 34, 40],
            "t_moy": [10, 15, 20, 25],
            "precip": [1, 2, None, 3],
        }

        self.assertEqual(indicateurs.calculer_moyenne_gel_annuel(donnees, -4), 1.5)
        self.assertEqual(indicateurs.calculer_moyenne_stress_annuel(donnees, 35), 1.0)
        self.assertEqual(indicateurs.calculer_moyenne_topt_annuel(donnees, 15, 20), 1.0)
        self.assertEqual(indicateurs.calculer_moyenne_gdd_annuel(donnees, 10), 15.0)
        self.assertEqual(indicateurs.calculer_moyenne_pluie_annuelle(donnees), 3.0)

    def test_indicateurs_retournent_zero_pour_donnees_absentes(self):
        for calcul, seuils in (
            (indicateurs.calculer_moyenne_gel_annuel, (-4,)),
            (indicateurs.calculer_moyenne_stress_annuel, (35,)),
            (indicateurs.calculer_moyenne_topt_annuel, (15, 20)),
            (indicateurs.calculer_moyenne_gdd_annuel, (10,)),
            (indicateurs.calculer_moyenne_pluie_annuelle, ()),
        ):
            self.assertEqual(calcul({}, *seuils), 0)

    def test_correction_par_anomalie_est_bornee_a_zero(self):
        self.assertEqual(indicateurs.corriger_par_anomalie(10, 8, 12), 14)
        self.assertEqual(indicateurs.corriger_par_anomalie(10, 15, 2), 0)

    def test_bilan_hydrique_autorise_valeurs_negatives(self):
        resultat = indicateurs.corriger_par_anomalie(
            100, 300, 30, autoriser_negatif=True
        )

        self.assertEqual(resultat, -170)

    def test_calcul_et0(self):
        et0 = indicateurs.calculer_et0(
            15, 25, 20, 48.85, "2025-06-21"
        )

        self.assertAlmostEqual(et0, 4.6913, places=4)
    
    def test_moyenne_bilan_hydrique_annuel(self):
        meteo = {
            "eau": {
                "date": ["2024-06-01", "2024-06-02", "2025-06-01"],
                "precip": [1, 2, 6],
            },
            "tmin": {"t_min": [15, 15, 15]},
            "tmax": {"t_max": [25, 25, 25]},
            "tmoy": {"t_moy": [20, 20, 20]},
        }

        with patch.object(indicateurs, "calculer_et0", return_value=4):
            bilan = indicateurs.calculer_moyenne_bilan_hydrique_annuel(
                meteo, 48.85
            )

        self.assertEqual(bilan, -1.5)               
    def test_resumer_moyenne_et_appaire_les_modeles(self):
        valeurs = {
            "reel": {"gdd": 100, "nb_jours_gel": 4, "nb_jours_stress_thermique": 2, "nb_jours_topt": 5, "bilan_hydrique": 200},
            "passe_1": {"gdd": 110, "nb_jours_gel": 3, "nb_jours_stress_thermique": 4, "nb_jours_topt": 6, "bilan_hydrique": 210},
            "passe_2": {"gdd": 130, "nb_jours_gel": 5, "nb_jours_stress_thermique": 6, "nb_jours_topt": 8, "bilan_hydrique": 230},
            "futur_1": {"gdd": 140, "nb_jours_gel": 1, "nb_jours_stress_thermique": 5, "nb_jours_topt": 7, "bilan_hydrique": 220},
            "futur_2": {"gdd": 150, "nb_jours_gel": 7, "nb_jours_stress_thermique": 9, "nb_jours_topt": 9, "bilan_hydrique": 240},
        }
        reel = SimpleNamespace(id_modele=None, **valeurs["reel"])
        passe_1 = SimpleNamespace(id_modele=1, **valeurs["passe_1"])
        passe_2 = SimpleNamespace(id_modele=2, **valeurs["passe_2"])
        futur_1 = SimpleNamespace(id_modele=1, **valeurs["futur_1"])
        futur_2 = SimpleNamespace(id_modele=2, **valeurs["futur_2"])

        resultat = indicateurs._resumer(
            [reel, passe_1, passe_2],
            [futur_1, futur_2],
            {1: "Modele A", 2: "Modele B"},
        )

        self.assertEqual(resultat["moyenne_gdd_reel"], 100)
        self.assertEqual(resultat["moyenne_gdd_passe"], 120)
        self.assertEqual(resultat["moyenne_gdd_horizon"], 145)
        self.assertEqual(resultat["modeles_gel"], [
            {"nom": "Modele A", "passe": 3, "horizon": 1},
            {"nom": "Modele B", "passe": 5, "horizon": 7},
        ])

    @patch.object(indicateurs, "clientAPI")
    def test_recuperer_meteo_valide_et_verifie_les_series(self, client):
        client.MODELE_ARCHIVE = "archive-model"
        client.ARCHIVE_URL = "https://archive.example"
        client.requete.return_value = {
            "daily": {
                "time": ["2024-01-01", "2024-01-02"],
                "temperature_2m_min": [1, 2],
                "temperature_2m_max": [8, 9],
                "temperature_2m_mean": [4, 5],
                "precipitation_sum": [0, 3],
            }
        }
        commune = SimpleNamespace(latitude=48.8, longitude=2.3)
        horizon = SimpleNamespace(date_debut="2024-01-01", date_fin="2024-01-02")

        resultat = indicateurs.recuperer_meteo(commune, horizon)

        self.assertEqual(resultat["tmin"], {"date": ["2024-01-01", "2024-01-02"], "t_min": [1, 2]})
        params = client.requete.call_args.args[0]
        self.assertEqual(params["latitude"], 48.8)
        self.assertIn("temperature_2m_min", params["daily"])

    @patch.object(indicateurs, "clientAPI")
    def test_recuperer_meteo_rejette_une_serie_incoherente(self, client):
        client.MODELE_ARCHIVE = "archive-model"
        client.ARCHIVE_URL = "https://archive.example"
        client.requete.return_value = {
            "daily": {
                "time": ["2024-01-01", "2024-01-02"],
                "temperature_2m_min": [1],
                "temperature_2m_max": [8, 9],
                "temperature_2m_mean": [4, 5],
                "precipitation_sum": [0, 3],
            }
        }

        with self.assertRaisesRegex(ValueError, "incohérentes"):
            indicateurs.recuperer_meteo(
                SimpleNamespace(latitude=48.8, longitude=2.3),
                SimpleNamespace(date_debut="2024-01-01", date_fin="2024-01-02"),
            )

    def test_historique_est_isole_par_proprietaire(self):
        session = MagicMock()
        requete = session.query.return_value
        requete.filter_by.return_value.first.side_effect = [None, None, object()]

        indicateurs._enregistrer_consultation(session, {"identifiant": "alice"}, 10, 2)
        indicateurs._enregistrer_consultation(session, {"identifiant": "bob"}, 10, 2)
        indicateurs._enregistrer_consultation(session, {"identifiant": "alice"}, 10, 2)

        self.assertEqual(session.add.call_count, 2)
        proprietaires = [
            appel.args[0].identifiant for appel in session.add.call_args_list
            if isinstance(appel.args[0], Fact_historique)
        ]
        self.assertEqual(proprietaires, ["alice", "bob"])


if __name__ == "__main__":
    unittest.main()
