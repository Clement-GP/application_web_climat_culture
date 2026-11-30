from flask import render_template, Blueprint, request
from models.db import Session
from models.dimension import Dim_commune, Dim_culture
from services.openMeteoAPI import OpenMeteoClient
from services.cachedOpenMeteoAPI import CachedOpenMeteoClient


projection_bp = Blueprint('projection', __name__)

@projection_bp.route("/projection", methods=["GET"])
def projection():
    """
    # TODO commenter
    """
    session = Session()
    
    liste_communes = session.query(Dim_commune).all()
    liste_cultures = session.query(Dim_culture).all()
    
    return render_template("projection.html", 
                           liste_communes=liste_communes, 
                           liste_cultures=liste_cultures)
    
@projection_bp.route("/resultat", methods=["GET"])
def resultat():
    # Récuperer les éléments du formulaire
    commune_brut = request.args.get("commune", "00000")
    commune_insee = commune_brut[-5:]
    culture = request.args.get("culture")
    date_debut = request.args.get("date_debut")
    date_fin = request.args.get("date_fin")
    
    # try:
    session = Session()
    commune = session.query(Dim_commune).where(Dim_commune.code_insee == commune_insee).first()
    
    clientAPI = CachedOpenMeteoClient(OpenMeteoClient)
    resultats = clientAPI.recuperer_tmin(commune.latitude, commune.longitude, date_debut, date_fin) # type: ignore #BROKEN
    
    
    # except:
    #     return render_template("error.html")
    
    return render_template("resultat.html",
                           commune=commune,
                           culture=culture,
                           date_debut=date_debut,
                           date_fin=date_fin,
                           resultats=resultats)