from flask import render_template, Blueprint, request, flash
from flask_login import login_required, logout_user, current_user
from utils.utilisateurConnecte import UtilisateurConnecte
from utils.motDePasse import MotDePasse
from models.db import Session
from models.dimension import Utilisateur as DBUtilisateur, Fact_indicateur

utilisateur_bp = Blueprint('utilisateur', __name__)

@utilisateur_bp.route("/utilisateur/formulaireConnexion")
def formulaireConnexion():
    return render_template("utilisateur/formulaireConnexion.html")

@utilisateur_bp.route("/utilisateur/connexionUtilisateur", methods=["POST"])
def connexionUtilisateur():
    identifiant = request.form.get("Identifiant")
    mdp = request.form.get("mdp")
    
    try:
        if identifiant is None or mdp is None:
            raise Exception("Les paramètres renseignés sont incorrect")
    
        
        if not UtilisateurConnecte.connexion(identifiant, mdp):
            flash("Identifiant ou mot de passe incorrect", "warning")
            return render_template("utilisateur/formulaireConnexion.html")
        
        flash("Connexion réussie", "success")
    
    except Exception as e:
            return render_template("error.html", erreur=str(e))
    
    return render_template("accueil.html")

@utilisateur_bp.route("/utilisateur/deconnexionUtilisateur")
@login_required
def deconnexionUtilisateur():
    logout_user()
    flash("Vous avez été déconnécté", "success")
    
    return render_template("accueil.html")

@utilisateur_bp.route("/utilisateur/formulaireUtilisateur")
def formulaireUtilisateur():
    return render_template("utilisateur/formulaireUtilisateur.html")

@utilisateur_bp.route("/utilisateur/creationUtilisateur", methods=["POST"])
def creationUtilisateur():
    identifiant = request.form.get("Identifiant")
    mdp1 = request.form.get("mdp1")
    mdp2 = request.form.get("mdp2")
    
    try:
    
        if identifiant is None or mdp1 is None or mdp1 != mdp2:
            raise Exception("Les paramètres renseignés sont incorrect")
        
        session = Session()
        
        if session.query(DBUtilisateur.identifiant).filter(DBUtilisateur.identifiant == identifiant).first() is not None:
            flash("Un utilisateur avec cet identifiant existe déjà !!!",
                "warning")
            return render_template("utilisateur/formulaireUtilisateur.html")
        
        utilisateur = DBUtilisateur(identifiant=identifiant, mdp=MotDePasse.hacher(mdp1))
        session.add(utilisateur)
        session.commit()
        
        session.close()
        
        flash("Utilisateur créé",
            "success")
        
    except Exception as e:
        return render_template("error.html", erreur=str(e))
    
    return render_template("utilisateur/formulaireConnexion.html")

@utilisateur_bp.route("/utilisateur/suppressionUtilisateur", methods=["POST"])
@login_required
def suppressionUtilisateur():
    
    try:
        
        mdp = request.form.get("mdp")
        
        if mdp is None:
            raise Exception("Les arguments sont incorrect")
        
        session = Session()
        
        utilisateur = session.query(DBUtilisateur).filter(DBUtilisateur.identifiant == current_user.id).first()
        
        if utilisateur is None or not MotDePasse.verifier(mdp, str(utilisateur.mdp)):
            flash("Mot de passe incorrecte", "warning")
            return render_template("utilisateur/compte.html")
        
        session.query(Fact_indicateur).where(Fact_indicateur.identifiant == current_user.id).delete()
        session.query(DBUtilisateur).where(DBUtilisateur.identifiant == current_user.id).delete()
        session.commit()
        
        session.close()
        
    except Exception as e:
        return render_template("error.html", erreur=str(e))
    
    return render_template("accueil.html")

@utilisateur_bp.route("/utilisateur/compte")
@login_required
def compte():
    return render_template("utilisateur/compte.html")