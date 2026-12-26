import logging

from flask import render_template, Blueprint, request, flash, redirect
from flask_login import login_required, logout_user, current_user
from models.utilisateur_utils import (
    creer_utilisateur, changer_mot_de_passe, supprimer_utilisateur,
)
from models.utilisateurConnecte import UtilisateurConnecte
from config import Config
from utils.rate_limit import LoginRateLimiter

utilisateur_bp = Blueprint('utilisateur', __name__)
logger = logging.getLogger(__name__)
login_rate_limiter = LoginRateLimiter(
    Config.LOGIN_MAX_ATTEMPTS, Config.LOGIN_ATTEMPT_WINDOW_SECONDS
)
  
@utilisateur_bp.route("/utilisateur/formulaireConnexion")
def formulaireConnexion():
    return render_template("utilisateur/formulaireConnexion.html")
 
 
@utilisateur_bp.route("/utilisateur/connexionUtilisateur", methods=["POST"])
def connexionUtilisateur():
    identifiant = request.form.get("Identifiant")
    mdp = request.form.get("mdp")
    rate_key = request.remote_addr or "unknown"
 
    try:
        if not identifiant or not mdp:
            raise ValueError("Les paramètres renseignés sont incorrects")
        if not login_rate_limiter.allowed(rate_key):
            flash("Trop de tentatives. Réessayez dans quelques minutes.", "warning")
            return render_template("utilisateur/formulaireConnexion.html"), 429
        if not UtilisateurConnecte.connexion(identifiant, mdp):
            login_rate_limiter.record_failure(rate_key)
            flash("Identifiant ou mot de passe incorrect", "warning")
            return render_template("utilisateur/formulaireConnexion.html")
        login_rate_limiter.reset(rate_key)
    except Exception:
        logger.exception("Échec inattendu lors de la connexion")
        return render_template("error.html"), 500
 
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
        if (not identifiant or len(identifiant) > 32 or not mdp1
                or len(mdp1) < Config.MIN_PASSWORD_LENGTH or mdp1 != mdp2):
            raise ValueError("Les paramètres renseignés sont incorrects")
        if not creer_utilisateur(identifiant, mdp1):
            flash("Un utilisateur avec cet identifiant existe déjà !!!", "warning")
            return render_template("utilisateur/formulaireUtilisateur.html")
    except ValueError:
        flash(f"Le mot de passe doit contenir au moins {Config.MIN_PASSWORD_LENGTH} caractères.", "warning")
        return render_template("utilisateur/formulaireUtilisateur.html"), 400
    except Exception:
        logger.exception("Échec inattendu lors de la création d'un utilisateur")
        return render_template("error.html"), 500
 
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
    except Exception:
        logger.exception("Échec inattendu lors de la suppression d'un utilisateur")
        return render_template("error.html"), 500
 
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
        if (not ancien or not mdp1 or len(mdp1) < Config.MIN_PASSWORD_LENGTH
                or mdp1 != mdp2):
            raise ValueError("Les paramètres renseignés sont incorrects")
        if not changer_mot_de_passe(current_user.id, ancien, mdp1):
            flash("Mot de passe incorrect", "warning")
            return render_template("utilisateur/formulaireMotDePasse.html")
    except ValueError:
        flash(f"Le mot de passe doit contenir au moins {Config.MIN_PASSWORD_LENGTH} caractères.", "warning")
        return render_template("utilisateur/formulaireMotDePasse.html"), 400
    except Exception:
        logger.exception("Échec inattendu lors du changement de mot de passe")
        return render_template("error.html"), 500
 
    flash("Mot de passe modifié", "success")
    return render_template("utilisateur/compte.html")
