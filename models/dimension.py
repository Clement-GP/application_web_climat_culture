"""Modèles ORM SQLAlchemy représentant les tables de dimension et de faits."""

from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, Integer, String, ForeignKey, UniqueConstraint, Float
from sqlalchemy.orm import relationship

Base = declarative_base()

class Dim_commune(Base):
    """
    """Modèles ORM SQLAlchemy représentant les tables de dimension et de faits."""
    """
    __tablename__ = "dim_commune"
    
    
    code_insee = Column(String(10), primary_key=True)
    nom_commune = Column(String(100), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    altitude = Column(Float, nullable=False)
    
    def __repr__(self):
        return f"{self.nom_commune} - {self.code_insee}"
    
class Dim_culture(Base):
    """
    """Modèles ORM SQLAlchemy représentant les tables de dimension et de faits."""
    """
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
    """
    """Modèles ORM SQLAlchemy représentant les tables de dimension et de faits."""
    """
    __tablename__ = "dim_modele"
    
    id_modele = Column(Integer, primary_key=True, autoincrement=True)
    nom_modele = Column(String(20), nullable=False)
    
    def __repr__(self):
        return f"{self.nom_modele}"
    
class Dim_temps(Base): 
    """
    """Modèles ORM SQLAlchemy représentant les tables de dimension et de faits."""
    """
    __tablename__ = "dim_temps"
    
    id_temps = Column(Integer, primary_key=True, autoincrement=True)
    annee_horizon = Column(String(5), nullable=False)
    date_debut = Column(String(20), nullable=False)
    date_fin = Column(String(20), nullable=False)
    
    def __repr__(self):
        return f"{self.date_debut} - {self.date_fin}"
    
class Fact_indicateur(Base):
    """
    """Modèles ORM SQLAlchemy représentant les tables de dimension et de faits."""
    """
    __tablename__ = "fact_indicateur"
    
    id_indicateur = Column(Integer, primary_key=True, autoincrement=True)
    id_session = Column(Integer, nullable=False)
    id_utilisateur = Column(Integer, ForeignKey("utilisateur.id_utilisateur"), nullable=False)
    code_insee = Column(Integer, ForeignKey("dim_commune.code_insee"), nullable=False)
    id_temps = Column(Integer, ForeignKey("dim_temps.id_temps"), nullable=False)
    id_culture = Column(Integer, ForeignKey("dim_culture.id_culture"), nullable=False)
    id_modele = Column(Integer, ForeignKey("dim_modele.id_modele"),nullable=False)
    nb_jours_gel = Column(Integer, nullable=False)
    gdd = Column(Float, nullable=False)
    nb_jours_stress_thermique = Column(Integer, nullable=False)
    bilan_hydrique = Column(Float, nullable=False)
    Verdict = Column(String(200), nullable=False)
    
    def __repr__(self):
        return f"{self.id_indicateur}"
    
class Utilisateur(Base):
    """
    """Modèles ORM SQLAlchemy représentant les tables de dimension et de faits."""
    """
    __tablename__ = "utilisateur"
    
    identifiant = Column(String(100), primary_key=True, nullable=False)
    mdp = Column(String(100), nullable=False)
    
    def __repr__(self):
        return f"{self.identifiant}"
    
    