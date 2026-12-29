"""
Scritp de peuplement pour remplir la table dim_commune de la base de donnée

source : https://www.data.gouv.fr/datasets/liste-des-communes-de-france-code-insee-codes-postaux-epci-population-superficie-62-indicateurs?resource_id=c63fd0b1-7987-46f6-b779-8b3ed889090c
"""
from dotenv import load_dotenv
import pandas as pd
from sqlalchemy import create_engine, types
import os

load_dotenv()

url = f"mysql+pymysql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
url += f"@{os.getenv('DB_HOST')}/{os.getenv('DB_NAME')}"

colonnes_csv = ['code_insee', 'nom_standard', 'altitude_moyenne', 'latitude_centre', 'longitude_centre']

df = pd.read_csv('communes-france-2026.csv', usecols=colonnes_csv, dtype={
    'code_insee': str, 
    'nom_standard': str, 
    'altitude_moyenne': float, 
    'latitude_centre': float, 
    'longitude_centre': float
}, encoding='utf-8')

df = df.rename(columns={
    'nom_standard': 'nom_commune',
    'altitude_moyenne': 'altitude',
    'latitude_centre': 'latitude',
    'longitude_centre': 'longitude'
})

df = df[["code_insee", "nom_commune", "latitude", "longitude", "altitude"]]

engine = create_engine(url)

df.to_sql('dim_commune', con=engine, if_exists='append', index=False, chunksize=1000, method='multi', dtype={
    "code_insee": types.VARCHAR(5),
    "nom_commune": types.VARCHAR(255),
    "latitude": types.Float(),
    "longitude": types.Float(),
    "altitude": types.Float()
})

print(f"Import terminé avec succès : {len(df)} communes insérées dans dim_commune")

