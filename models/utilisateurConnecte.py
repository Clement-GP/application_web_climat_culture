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
            row = (
                session.query(DBUtilisateur.mdp)
                .filter(DBUtilisateur.identifiant == identifiant)
                .first()
            )

        if row is None or not MotDePasse.verifier(mdp, row.mdp):
            return False

        login_user(cls(identifiant))
        with Session() as session:
            row.dernierederniere_activite = date.today()
            session.commit()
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