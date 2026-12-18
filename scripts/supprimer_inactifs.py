from models.db import Session
from models.dimension import Utilisateur
from datetime import date, timedelta

JOURS_INACTIVITE = 30

def main():
    with Session() as session:
        date_deletion = date.today() - timedelta(days=JOURS_INACTIVITE)
        utilisateurs = session.query(Utilisateur).where(Utilisateur.derniere_activite < date_deletion).all()
        for u in utilisateurs:
            session.delete(u)
        session.commit()
        print(f"{len(utilisateurs)} utilisateur(s) supprimé(s)")
        
if __name__ == "__main__":
    main()