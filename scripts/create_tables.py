from dotenv import load_dotenv
from sqlalchemy import create_engine
from models.dimension import Base
import os

load_dotenv()

url = f"mysql+pymysql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
url += f"@{os.getenv('DB_HOST')}/{os.getenv('DB_NAME')}"

engine = create_engine(url)

print("Création des tables...")
Base.metadata.create_all(engine)
print("Création des tables terminée avec succès !")