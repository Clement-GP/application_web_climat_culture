from flask import render_template, Blueprint, request
from models.db import Session
from models.dimension import Dim_commune, Dim_culture
from services.openMeteoAPI import OpenMeteoClient
from services.cachedOpenMeteoAPI import CachedOpenMeteoClient


projection_bp = Blueprint('projection', __name__)

@projection_bp.route("/projection", methods=["GET"])
def projection():
    """Affiche le formulaire de sélection de commune et de culture pour la projection."""
    session = Session()
    
    liste_communes = session.query(Dim_commune).all()
    liste_cultures = session.query(Dim_culture).all()
    
    return render_template("projection.html", 
                           liste_communes=liste_communes, 
                           liste_cultures=liste_cultures)
    
@projection_bp.route("/projection/resultat", methods=["GET"])
def resultat():
    # Récuperer les éléments du formulaire
    commune_brut = request.args.get("commune", "00000")
    commune_insee = commune_brut[-5:]
    culture_nom = request.args.get("culture")
    date_debut = request.args.get("date_debut")
    date_fin = request.args.get("date_fin")
    
    try:
        session = Session()
        commune:Dim_commune = session.query(Dim_commune).where(Dim_commune.code_insee == commune_insee).first()
        culture:Dim_culture = session.query(Dim_culture).where(Dim_culture.nom_culture == culture_nom).first()
        
        clientAPI = CachedOpenMeteoClient(OpenMeteoClient())
        resultats = clientAPI.recuperer_tmin(commune.latitude, commune.longitude, date_debut, date_fin) # type: ignore

        jours_de_gel = sum(1 for x in resultats["t_min"] if float(x) <= culture.seuil_gel_c)

        if jours_de_gel >= 5:
            statut_culture = "non_viable"
        elif jours_de_gel >= 2:
            statut_culture = "menacee"
        else:
            statut_culture = "viable"
            
    except:
        return render_template("error.html")
    
    return render_template("resultat.html",
                           commune=commune,
                           culture=culture,
                           temp_gel=culture.seuil_gel_c,
                           jours_de_gel=jours_de_gel,
                           statut_culture=statut_culture,
                           resultats=resultats)