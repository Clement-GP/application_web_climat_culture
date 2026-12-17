from flask import render_template, Blueprint, request, flash, redirect
from flask_login import login_required, logout_user, current_user
from models.utilisateur_utils import (
    creer_utilisateur, changer_mot_de_passe, supprimer_utilisateur,
)
from models.utilisateurConnecte import UtilisateurConnecte
 
utilisateur_bp = Blueprint('utilisateur', __name__)
  
@utilisateur_bp.route("/utilisateur/formulaireConnexion")
def formulaireConnexion():
    return render_template("utilisateur/formulaireConnexion.html")
 
 
@utilisateur_bp.route("/utilisateur/connexionUtilisateur", methods=["POST"])
def connexionUtilisateur():
    identifiant = request.form.get("Identifiant")
    mdp = request.form.get("mdp")
 
    try:
        if not identifiant or not mdp:
            raise ValueError("Les paramètres renseignés sont incorrects")
        if not UtilisateurConnecte.connexion(identifiant, mdp):
            flash("Identifiant ou mot de passe incorrect", "warning")
            return render_template("utilisateur/formulaireConnexion.html")
    except Exception as e:
        return render_template("error.html", erreur=str(e))
 
    flash("Connexion réussie", "success")
    return redirect("/")
 
 
@utilisateur_bp.route("/utilisateur/deconnexionUtilisateur")
@login_required
def deconnexionUtilisateur():
    logout_user()
    flash("Vous avez été déconnecté", "success")
    return redirect("/")
 
 
@utilisateur_bp.route("/utilisateur/formulaireUtilisateur")
def formulaireUtilisateur():
    return render_template("utilisateur/formulaireUtilisateur.html")
 
 
@utilisateur_bp.route("/utilisateur/creationUtilisateur", methods=["POST"])
def creationUtilisateur():
    identifiant = request.form.get("Identifiant")
    mdp1 = request.form.get("mdp1")
    mdp2 = request.form.get("mdp2")
 
    try:
        if not identifiant or len(identifiant) > 32 or not mdp1 or mdp1 != mdp2:
            raise ValueError("Les paramètres renseignés sont incorrects")
        if not creer_utilisateur(identifiant, mdp1):
            flash("Un utilisateur avec cet identifiant existe déjà !!!", "warning")
            return render_template("utilisateur/formulaireUtilisateur.html")
    except Exception as e:
        return render_template("error.html", erreur=str(e))
 
    flash("Utilisateur créé", "success")
    return render_template("utilisateur/formulaireConnexion.html")
 
 
@utilisateur_bp.route("/utilisateur/suppressionUtilisateur", methods=["POST"])
@login_required
def suppressionUtilisateur():
    mdp = request.form.get("mdp")
 
    try:
        if not mdp:
            raise ValueError("Les paramètres renseignés sont incorrects")
        if not supprimer_utilisateur(current_user.id, mdp):
            flash("Mot de passe incorrect", "warning")
            return render_template("utilisateur/compte.html")
    except Exception as e:
        return render_template("error.html", erreur=str(e))
 
    logout_user()
    flash("Compte supprimé", "success")
    return redirect("/")
 
 
@utilisateur_bp.route("/utilisateur/compte")
@login_required
def compte():
    return render_template("utilisateur/compte.html")
 
 
@utilisateur_bp.route("/utilisateur/formulaireMotDePasse")
@login_required
def formulaireMotDePasse():
    return render_template("utilisateur/formulaireMotDePasse.html")
 
 
@utilisateur_bp.route("/utilisateur/changerMotDePasse", methods=["POST"])
@login_required
def changerMotDePasse():
    ancien = request.form.get("oldmdp")
    mdp1 = request.form.get("mdp1")
    mdp2 = request.form.get("mdp2")
 
    try:
        if not ancien or not mdp1 or mdp1 != mdp2:
            raise ValueError("Les paramètres renseignés sont incorrects")
        if not changer_mot_de_passe(current_user.id, ancien, mdp1):
            flash("Mot de passe incorrect", "warning")
            return render_template("utilisateur/formulaireMotDePasse.html")
    except Exception as e:
        return render_template("error.html", erreur=str(e))
 
    flash("Mot de passe modifié", "success")
    return render_template("utilisateur/compte.html")
 