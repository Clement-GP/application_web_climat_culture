from flask import render_template, Blueprint
from flask_login import login_required
from utils.utilisateurConnecte import UtilisateurConnecte

utilisateur_bp = Blueprint('Utilisateur', __name__)

@utilisateur_bp.route("/utilisateur/connexionUtilisateur", methods=["POST"])
def connexionUtilisateur():
    return render_template("accueil.html")

@utilisateur_bp.route("/utilisateur/deconnexionUtilisateur")
@login_required
def deconnexionUtilisateur():
    return render_template("accueil.html")

@utilisateur_bp.route("/utilisateur/formulaireUtilisateur")
def formulaireUtilisateur():
    return render_template("utilisateur/formulaireUtilisateur.html")

@utilisateur_bp.route("/utilisateur/creationUtilisateur", methods=["POST"])
def creationUtilisateur():
    return render_template("accueil.html")

@utilisateur_bp.route("/utilisateur/suppressionUtilisateur")
@login_required
def suppressionUtilisateur():
    return render_template("accueil.html")
