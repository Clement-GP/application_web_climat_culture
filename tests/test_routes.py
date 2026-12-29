"""Tests de contrat HTTP des routes Flask, indépendants de la base réelle."""

import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# L'application exige ces variables dès l'import. Valeurs factices : ni fichier
# .env ni base de données ne sont nécessaires pour ces tests.
for nom in ("SECRET_KEY_FLASK", "POIVRE", "DB_USER", "DB_PASSWORD", "DB_HOST", "DB_NAME"):
    os.environ.setdefault(nom, "test")

from app import app
from controllers import projection as projection_controller
from models.utilisateurConnecte import UtilisateurConnecte


class TestRoutes(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True, SECRET_KEY="cle-de-test")
        self.client = app.test_client()

    def post(self, chemin, data=None):
        """Envoie un POST avec un jeton CSRF valide."""
        with self.client.session_transaction() as session:
            session["csrf_token"] = "jeton-de-test"
        return self.client.post(chemin, data={**(data or {}), "csrf_token": "jeton-de-test"})

    def test_post_sans_jeton_csrf_est_rejete(self):
        with self.assertLogs(app.logger, "WARNING"):
            response = self.client.post("/projection/clear")
        self.assertEqual(response.status_code, 400)

    def test_pages_publiques_et_faq(self):
        for chemin in ("/", "/apropos", "/faq", "/utilisateur/formulaireConnexion", "/utilisateur/formulaireUtilisateur"):
            with self.subTest(chemin=chemin):
                response = self.client.get(chemin)
                self.assertEqual(response.status_code, 200)
        self.assertIn(b"CC BY 4.0", self.client.get("/faq").data)

    def test_routes_protegees_redirigent_vers_la_connexion(self):
        for chemin in ("/utilisateur/compte", "/utilisateur/formulaireMotDePasse", "/utilisateur/deconnexionUtilisateur"):
            with self.subTest(chemin=chemin):
                response = self.client.get(chemin)
                self.assertEqual(response.status_code, 302)
                self.assertIn("formulaireUtilisateur", response.location)

    @patch.object(projection_controller, "lister_choix_projection", return_value={
        "liste_communes": [], "liste_cultures": [], "liste_horizons": []
    })
    def test_route_projection_affiche_le_formulaire(self, _choix):
        response = self.client.get("/projection")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Choisissez une commune", response.data)

    @patch.object(projection_controller, "calculer_projection", side_effect=ValueError("paramètres invalides"))
    def test_route_resultat_transmet_le_proprietaire_anonyme(self, calculer):
        with self.assertLogs(projection_controller.logger, "ERROR"):
            response = self.client.get("/projection/resultat?commune=75000&culture=1&horizon=2")
        self.assertEqual(response.status_code, 500)
        # Le détail de l'erreur ne doit pas être montré au visiteur
        self.assertNotIn("paramètres invalides".encode(), response.data)
        proprietaire = calculer.call_args.args[3]
        self.assertIn("id_session", proprietaire)
        self.assertTrue(proprietaire["id_session"])

    @patch.object(projection_controller, "recuperer_historique", return_value={
        "liste_fact_indicateur": [], "liste_communes": [], "liste_horizon": [],
        "liste_culture": [], "liste_modele": []
    })
    def test_route_historique_est_accessible(self, _historique):
        self.assertEqual(self.client.get("/projection/historique").status_code, 200)

    @patch.object(projection_controller, "actualiser_indicateurs")
    def test_route_actualiser_redirige_vers_le_resultat(self, actualiser):
        response = self.post("/projection/actualiser", data={
            "commune": "75000", "culture": "1", "horizon": "2"
        })
        self.assertEqual(response.status_code, 302)
        self.assertIn("/projection/resultat", response.location)
        actualiser.assert_called_once_with("75000", "2")

    @patch.object(projection_controller, "supprimer_indicateurs")
    def test_routes_de_suppression_utilisent_la_session_du_visiteur(self, supprimer):
        response = self.post("/projection/clear")
        self.assertEqual(response.status_code, 302)
        proprietaire = supprimer.call_args.args[0]
        self.assertIn("id_session", proprietaire)

        response = self.post("/projection/session/clear")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["ok"])
        self.assertTrue(supprimer.call_args.kwargs["anonymes_seulement"])

    def test_proprietaire_connecte_est_l_identifiant_du_compte(self):
        with app.test_request_context("/"):
            from flask_login import login_user, logout_user

            login_user(UtilisateurConnecte("alice"))
            self.assertEqual(projection_controller.proprietaire_courant(), {"identifiant": "alice"})
            logout_user()


if __name__ == "__main__":
    unittest.main()