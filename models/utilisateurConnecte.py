from flask_login import LoginManager, UserMixin, login_user, current_user
from models.db import Session
from models.dimension import Utilisateur as DBUtilisateur
from utils.MotDePasse import MotDePasse
from datetime import date

login_manager = LoginManager()


class UtilisateurConnecte(UserMixin):
    """
    Représente un utilisateur connecté à l'application.

    Utilisée par Flask-Login pour gérer l'authentification
    et les sessions utilisateur.
    """

    def __init__(self, identifiant: str):
        self.id = identifiant

    @classmethod
    def connexion(cls, identifiant: str, mdp: str) -> bool:
        with Session() as session:
            utilisateur = (
                session.query(DBUtilisateur)
                .filter(DBUtilisateur.identifiant == identifiant)
                .first()
            )

            if utilisateur is None or not MotDePasse.verifier(mdp, utilisateur.mdp):
                return False

            utilisateur.derniere_activite = date.today()
            session.commit()

        login_user(cls(identifiant))
        return True

    @classmethod
    def get_current_user(cls):
        return current_user


@login_manager.user_loader
def charger_utilisateur(identifiant: str):
    with Session() as session:
        existe = (
            session.query(DBUtilisateur.identifiant)
            .filter(DBUtilisateur.identifiant == identifiant)
            .first()
        )
    return UtilisateurConnecte(identifiant) if existe else None