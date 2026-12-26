"""
Accès à la base de données pour les utilisateurs.
Ce module ne dépend pas de Flask.
"""
from models.db import Session
from models.dimension import Utilisateur, Fact_historique
from utils.MotDePasse import MotDePasse
from datetime import date
 
 
def creer_utilisateur(identifiant, mdp):
    """Crée un compte. Retourne False si l'identifiant est déjà pris."""
    with Session() as session:
        if session.query(Utilisateur).filter_by(identifiant=identifiant).first():
            return False
        session.add(Utilisateur(identifiant=identifiant, mdp=MotDePasse.hacher(mdp), derniere_activite=date.today()))
        session.commit()
        return True
 
 
def changer_mot_de_passe(identifiant, ancien_mdp, nouveau_mdp):
    """Change le mot de passe. Retourne False si l'ancien est incorrect."""
    with Session() as session:
        utilisateur = _verifier(session, identifiant, ancien_mdp)
        if utilisateur is None:
            return False
        utilisateur.mdp = MotDePasse.hacher(nouveau_mdp)  # type: ignore
        session.commit()
        return True
 
 
def supprimer_utilisateur(identifiant, mdp):
    """Supprime le compte et son historique. Retourne False si mdp incorrect."""
    with Session() as session:
        utilisateur = _verifier(session, identifiant, mdp)
        if utilisateur is None:
            return False
        # L'historique d'abord, car il référence l'utilisateur
        session.query(Fact_historique).filter_by(identifiant=identifiant).delete()
        session.delete(utilisateur)
        session.commit()
        return True
 
 
def _verifier(session, identifiant, mdp):
    """Retourne l'utilisateur si le mot de passe est correct, sinon None."""
    utilisateur = session.query(Utilisateur).filter_by(identifiant=identifiant).first()
    if utilisateur is None or not MotDePasse.verifier(mdp, str(utilisateur.mdp)):
        return None
    return utilisateur
 