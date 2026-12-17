"""
Module contenant les classes de dimension et de faits pour la base de données.
"""
 
from sqlalchemy import Column, Float, ForeignKey, Integer, String, UniqueConstraint, DATE
from sqlalchemy.orm import declarative_base
 
Base = declarative_base()
 
 
class Dim_commune(Base):
    """Table de dimension représentant les communes."""
    __tablename__ = "dim_commune"
 
    code_insee = Column(String(10), primary_key=True)
    nom_commune = Column(String(100), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    altitude = Column(Float, nullable=False)
 
    def __repr__(self):
        return f"{self.nom_commune} - {self.code_insee}"
 
 
class Dim_culture(Base):
    """Table de dimension représentant les cultures."""
    __tablename__ = "dim_culture"
 
    id_culture = Column(Integer, primary_key=True, autoincrement=True)
    nom_culture = Column(String(100), nullable=False)
    t_base_c = Column(Float, nullable=False)
    gdd_maturite_cj = Column(Float, nullable=True, default=None)
    seuil_gel_c = Column(Float, nullable=False)
    besoin_eau_mm = Column(Float, nullable=False)
    t_opt_min_c = Column(Float, nullable=False)
    t_opt_max_c = Column(Float, nullable=False)
    seuil_stress_thermique_c = Column(Float, nullable=False)
    source = Column(String(500), nullable=False)
 
    def __repr__(self):
        return f"{self.nom_culture}"
 
 
class Dim_modele(Base):
    """Table de dimension représentant les modèles climatiques."""
    __tablename__ = "dim_modele"
 
    id_modele = Column(Integer, primary_key=True, autoincrement=True)
    nom_modele = Column(String(20), nullable=False)
 
    def __repr__(self):
        return f"{self.nom_modele}"
 
 
class Dim_temps(Base):
    """Table de dimension représentant les horizons temporels (1 = passé)."""
    __tablename__ = "dim_temps"
 
    id_temps = Column(Integer, primary_key=True, autoincrement=True)
    annee_horizon = Column(String(5), nullable=False)
    date_debut = Column(String(20), nullable=False)
    date_fin = Column(String(20), nullable=False)
 
    def __repr__(self):
        return f"{self.date_debut} - {self.date_fin}"
 
 
class Fact_combinaison(Base):
    """Combinaison unique commune / horizon / culture."""
    __tablename__ = "fact_combinaison"
    __table_args__ = (UniqueConstraint("code_insee", "id_temps", "id_culture"),)
 
    id_combinaison = Column(Integer, primary_key=True, autoincrement=True)
    code_insee = Column(String(10), ForeignKey("dim_commune.code_insee", ondelete="CASCADE", name="fk_comb_commune"), nullable=False)
    id_temps = Column(Integer, ForeignKey("dim_temps.id_temps", ondelete="CASCADE", name="fk_comb_temps"), nullable=False)
    id_culture = Column(Integer, ForeignKey("dim_culture.id_culture", ondelete="CASCADE", name="fk_comb_culture"), nullable=False)
 
 
class Fact_indicateur(Base):
    """Indicateurs d'une combinaison, pour un modèle (NULL = données réelles)."""
    __tablename__ = "fact_indicateur"
    __table_args__ = (UniqueConstraint("id_combinaison", "id_modele"),)
 
    id_indicateur = Column(Integer, primary_key=True, autoincrement=True)
    id_combinaison = Column(Integer, ForeignKey("fact_combinaison.id_combinaison", ondelete="CASCADE", name="fk_ind_comb"), nullable=False)
    id_modele = Column(Integer, ForeignKey("dim_modele.id_modele", ondelete="CASCADE", name="fk_ind_modele"), nullable=True)
    nb_jours_gel = Column(Float, nullable=False)
    gdd = Column(Float, nullable=False)
    nb_jours_stress_thermique = Column(Float, nullable=False)
    nb_jours_topt = Column(Float, nullable=False)
    bilan_hydrique = Column(Float, nullable=False)  # pluie annuelle moyenne (mm)
 
    def __repr__(self):
        return f"{self.id_indicateur}"
 
 
class Utilisateur(Base):
    """Table représentant les utilisateurs de l'application."""
    __tablename__ = "utilisateur"
 
    identifiant = Column(String(32), primary_key=True, nullable=False)
    mdp = Column(String(100), nullable=False)
    derniere_activite = Column(DATE, nullable=False) 	
 
    def __repr__(self):
        return f"{self.identifiant}"
 
 
class Fact_historique(Base):
    """Table reliant les utilisateurs aux projections qu'ils ont effectuées."""
    __tablename__ = "fact_historique"
 
    id_consultation = Column(Integer, primary_key=True, autoincrement=True)
    id_session = Column(String(32), nullable=True)
    identifiant = Column(String(32), ForeignKey("utilisateur.identifiant", ondelete="CASCADE", name="fk_hist_utilisateur"), nullable=True)
    id_combinaison = Column(Integer, ForeignKey("fact_combinaison.id_combinaison", ondelete="CASCADE", name="fk_hist_comb"), nullable=False)
 
    def __repr__(self):
        return f"{self.id_session}/{self.identifiant} : {self.id_combinaison}"
 