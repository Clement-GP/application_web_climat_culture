"""
Configuration de la base de données.

Ce module initialise :
- le moteur SQLAlchemy ;
- la fabrique de sessions utilisée par l'application.
"""

# Importation des modules nécessaires
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from config import Config

engine = create_engine(
    Config.db_url(),
    pool_pre_ping=True,
    pool_recycle=1800,
    pool_timeout=10,
)

Session = sessionmaker(
    bind=engine,
    expire_on_commit=False,
)