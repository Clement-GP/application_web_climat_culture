from flask import render_template, Blueprint, request, redirect, jsonify
from flask_login import current_user
from models.db import Session
from models.dimension import Dim_commune, Dim_culture, Dim_temps, Dim_modele, Fact_indicateur
from services.openMeteoAPI import OpenMeteoClient
from services.cachedOpenMeteoAPI import CachedOpenMeteoClient
from utils.sessionFlask import SessionFlask
from models.indicateurs_utils import calculer_moyenne_stress_annuel


projection_bp = Blueprint('projection', __name__)

MOIS = (
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
)


def formater_date_francaise(date_iso: str) -> str:
    """Transforme une date ISO en date lisible en français."""
    annee, mois, jour = date_iso.split("-")
    jour_formate = "1er" if jour == "01" else str(int(jour))
    return f"{jour_formate} {MOIS[int(mois) - 1]} {annee}"

clientAPI = CachedOpenMeteoClient(
    OpenMeteoClient(),
    duree_vie_seconde=300
)

@projection_bp.route("/projection", methods=["GET"])
def projection():
    """Affiche le formulaire de sélection de commune et de culture pour la projection."""
    session = Session()
    
    liste_communes = session.query(Dim_commune).all()
    liste_cultures = session.query(Dim_culture).all()
    liste_horizons = session.query(Dim_temps).all()
    
    session.close()
    
    return render_template("projection/projection.html", 
                           liste_communes=liste_communes, 
                           liste_cultures=liste_cultures,
                           liste_horizons=liste_horizons)
    
@projection_bp.route("/projection/resultat", methods=["GET"])
def resultat():
    
    commune_insee = request.args.get("commune")
    culture_nom = request.args.get("culture")
    horizon_id = request.args.get("horizon")
            
    session = Session()
    commune:Dim_commune = session.query(Dim_commune).where(Dim_commune.code_insee == commune_insee).first()
    culture:Dim_culture = session.query(Dim_culture).where(Dim_culture.nom_culture == culture_nom).first()
    horizon:Dim_temps = session.query(Dim_temps).where(Dim_temps.id_temps == horizon_id).first()
            
    if (commune is None or culture is None or horizon is None):
        raise Exception("Les paramètres renseignés sont incorrects")
        
    resultats_tmin_passe = clientAPI.recuperer_tmin(commune.latitude, commune.longitude, "2011-01-01", "2020-12-31") # type: ignore
    resultats_tmin = clientAPI.recuperer_tmin(commune.latitude, commune.longitude, str(horizon.date_debut), str(horizon.date_fin)) # type: ignore

            resultats_tmax_passe = clientAPI.recuperer_tmax(commune.latitude, commune.longitude, "2010-01-01", "2020-12-31")
            resultats_tmax = clientAPI.recuperer_tmax(commune.latitude, commune.longitude, str(horizon.date_debut), str(horizon.date_fin))

    jours_de_gel = sum(1 for x in resultats_tmin["t_min"] if float(x) <= culture.seuil_gel_c)

            moyenne_stress_passe = calculer_moyenne_stress_annuel(resultats_tmax_passe, culture.seuil_stress_thermique_c)
            moyenne_stress_horizon = calculer_moyenne_stress_annuel(resultats_tmax, culture.seuil_stress_thermique_c)

            jours_stress_thermique = sum(1 for x in resultats_tmax["t_max"] if x is not None and float(x) >= culture.seuil_stress_thermique_c)

    if jours_de_gel >= 5:
        statut_culture = "non_viable"
    elif jours_de_gel >= 2:
        statut_culture = "menacee"
    else:
        statut_culture = "viable"
        
    criteres = {
        "code_insee": commune.code_insee,
        "id_temps": horizon.id_temps,
        "id_culture": culture.id_culture,
        "id_modele": 1,  # TODO
    }

    if current_user.is_authenticated:
        criteres["identifiant"] = current_user.id
    else:
        criteres["id_session"] = SessionFlask.getSessionID()
        
    try:    
        indicateur = session.query(Fact_indicateur).filter_by(**criteres).first()
        
        if indicateur is None:
            
            indicateur = Fact_indicateur(
                **criteres,
                nb_jours_gel=jours_de_gel,
                gdd=0,  # TODO
                nb_jours_stress_thermique=jours_stress_thermique,
                bilan_hydrique=0,  # TODO
                verdict=statut_culture,
            )
            session.add(indicateur)
        session.commit()
        session.close()
            
    except Exception as e:
        return render_template("error.html", erreur=str(e))
    
    return render_template("projection/resultat.html",
                           commune=commune,
                           culture=culture,
                           horizon=horizon,
                           temp_gel=culture.seuil_gel_c,
                           jours_de_gel=jours_de_gel,
                           statut_culture=statut_culture,
                           resultats=resultats_tmin,
                           resultats_passe=resultats_tmin_passe,
                           jours_stress_thermique=jours_stress_thermique,
                           moyenne_stress_passe=moyenne_stress_passe,
                           moyenne_stress_horizon=moyenne_stress_horizon)

@projection_bp.route("/projection/historique")
def historique():
    session = Session()
    
    if current_user.is_authenticated:
        liste_fact_indicateur = session.query(Fact_indicateur).where(Fact_indicateur.identifiant == current_user.id).all()
    else:
        liste_fact_indicateur = session.query(Fact_indicateur).where(Fact_indicateur.id_session == SessionFlask.getSessionID()).all()
    
    liste_communes = session.query(Dim_commune.code_insee, Dim_commune.nom_commune).all()
    liste_horizon = session.query(Dim_temps.id_temps, Dim_temps.annee_horizon).all()
    liste_culture = session.query(Dim_culture.id_culture, Dim_culture.nom_culture).all()
    liste_modele = session.query(Dim_modele.id_modele, Dim_modele.nom_modele).all()
    
    session.close()
    
    return render_template("projection/historique.html",
                           liste_fact_indicateur=liste_fact_indicateur,
                           liste_communes=liste_communes,
                           liste_horizon=liste_horizon,
                           liste_culture=liste_culture,
                           liste_modele=liste_modele)
    
@projection_bp.route("/projection/clear")
def clear():
    session = Session()
    
    if current_user.is_authenticated:
        session.query(Fact_indicateur).where(Fact_indicateur.identifiant == current_user.id).delete()
    else:
        session.query(Fact_indicateur).where(Fact_indicateur.id_session == SessionFlask.getSessionID()).delete()
    session.commit()
    session.close()
    
    return redirect("/projection/historique")

@projection_bp.route("/projection/session/clear", methods=["POST"])
def clear_anonymous_session():
    """Nettoie immédiatement les recherches d'un visiteur qui quitte le site."""
    if not current_user.is_authenticated:
        session = Session()
        session.query(Fact_indicateur).filter(
            Fact_indicateur.id_session == SessionFlask.getSessionID(),
            Fact_indicateur.identifiant.is_(None),
        ).delete(synchronize_session=False)
        session.commit()
        session.close()
    return jsonify({"ok": True})
