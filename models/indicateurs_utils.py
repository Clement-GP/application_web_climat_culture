"""
Logique métier et accès aux données des indicateurs climatiques.
Ce module ne dépend pas de Flask : le propriétaire des recherches lui est
passé en paramètre.
"""
import time
 
from sqlalchemy.exc import SQLAlchemyError
 
from models.db import Session
from models.dimension import Dim_commune, Dim_culture, Dim_temps, Dim_modele, Fact_indicateur, Consultation
from services.openMeteoAPI import OpenMeteoClient
from services.cachedOpenMeteoAPI import CachedOpenMeteoClient
 
 
clientAPI = CachedOpenMeteoClient(
    OpenMeteoClient(),
    duree_vie_seconde=300
)
 
 
class ErreurEnregistrement(Exception):
    """Échec de la sauvegarde d'un indicateur."""

def calculer_moyenne_stress_annuel(donnees_tmax, seuil_stress):
    if not donnees_tmax or "date" not in donnees_tmax or "t_max" not in donnees_tmax:
        return 0
    par_annee = {}
    seuil = float(seuil_stress)
    for date_jour, tmax in zip(donnees_tmax["date"], donnees_tmax["t_max"]):
        annee = str(date_jour)[:4]
        par_annee.setdefault(annee, 0)
        if tmax is not None and float(tmax) > seuil:
            par_annee[annee] += 1
    nb_annees = len(par_annee)
    return round(sum(par_annee.values()) / nb_annees, 2) if nb_annees > 0 else 0

def calculer_moyenne_gel_annuel(donnees_tmin, seuil_gel):
    if not donnees_tmin or "date" not in donnees_tmin or "t_min" not in donnees_tmin:
        return 0
    par_annee = {}
    seuil = float(seuil_gel)
    for date_jour, tmin in zip(donnees_tmin["date"], donnees_tmin["t_min"]):
        annee = str(date_jour)[:4]
        par_annee.setdefault(annee, 0)
        if tmin is not None and float(tmin) <= seuil:
            par_annee[annee] += 1
    nb_annees = len(par_annee)
    return round(sum(par_annee.values()) / nb_annees, 2) if nb_annees > 0 else 0
 
def calculer_moyenne_gdd_annuel(donnees_tmean, t_base_c):
    if not donnees_tmean or "date" not in donnees_tmean or "t_moy" not in donnees_tmean:
        return 0
    par_annee = {}
    t_base = float(t_base_c)
    for date_jour, t_moy in zip(donnees_tmean["date"], donnees_tmean["t_moy"]):
        annee = str(date_jour)[:4]
        par_annee.setdefault(annee, 0)
        if t_moy is not None:
            par_annee[annee] += max(0, float(t_moy) - t_base)
    nb_annees = len(par_annee)
    return round(sum(par_annee.values()) / nb_annees, 2) if nb_annees > 0 else 0

def calculer_moyenne_bilan_hydrique_annuel(donnees_eau, kc=1.0):
    """Bilan hydrique annuel moyen en mm : précipitations utiles − (ET₀ × Kc).

    Valeur négative = déficit hydrique (besoin d'irrigation),
    valeur positive = excédent.
    """
    if (not donnees_eau or "date" not in donnees_eau
            or "et0" not in donnees_eau or "precip" not in donnees_eau):
        return 0
    par_annee = {}
    kc = float(kc)
    for date_jour, et0, precip in zip(
        donnees_eau["date"], donnees_eau["et0"], donnees_eau["precip"]
    ):
        annee = str(date_jour)[:4]
        par_annee.setdefault(annee, 0)
        if et0 is None or precip is None:
            continue
        # Le 1 correspond à l'efficacité présumé de la pluie cad les pluis minime n'ont pas d'impact 
        # et ne devrait pas compter, ici on considère que la pluie est parfaite 
        # Le kc correpond aux coefficent cultural de la culture, commen il varie en fonction de sa croissance
        # il à été décidé de mettre 1 également
        par_annee[annee] += float(precip) * 1 - float(et0) * kc
    nb_annees = len(par_annee)
    return round(sum(par_annee.values()) / nb_annees, 2) if nb_annees > 0 else 0
 
def determiner_statut_culture():
    return "TODO" # TODO

def recuperer_meteo(commune, horizon):
    position = (commune.latitude, commune.longitude)
    periode = (str(horizon.date_debut), str(horizon.date_fin))
    HORIZON_PASSE_DEBUT = "2010-01-01"
    HORIZON_PASSE_FIN = "2020-12-31"
    return {
        "tmin_passe": clientAPI.recuperer_tmin(*position, HORIZON_PASSE_DEBUT, HORIZON_PASSE_FIN),
        "tmin": clientAPI.recuperer_tmin(*position, *periode),
        "tmax_passe": clientAPI.recuperer_tmax(*position, HORIZON_PASSE_DEBUT, HORIZON_PASSE_FIN),
        "tmax": clientAPI.recuperer_tmax(*position, *periode),
        "tmoy_passe": clientAPI.recuperer_tmoy(*position, HORIZON_PASSE_DEBUT, HORIZON_PASSE_FIN),
        "tmoy": clientAPI.recuperer_tmoy(*position, *periode),
        "eau_passe": clientAPI.recuperer_eau(*position, HORIZON_PASSE_DEBUT, HORIZON_PASSE_FIN),
        "eau": clientAPI.recuperer_eau(*position, *periode),
    }

_cache_choix = {"donnees": None, "expiration": 0.0} 
 
def lister_choix_projection():
    """Retourne les communes, cultures et horizons du formulaire (avec cache)."""
    if _cache_choix["donnees"] is not None and time.monotonic() < _cache_choix["expiration"]:
        return _cache_choix["donnees"]
 
    session = Session()
    try:
        donnees = {
            "liste_communes": session.query(Dim_commune).all(),
            "liste_cultures": session.query(Dim_culture).all(),
            "liste_horizons": session.query(Dim_temps).all(),
        }
    finally:
        session.close()
 
    _cache_choix["donnees"] = donnees
    _cache_choix["expiration"] = time.monotonic() + 600 # secondes (10 minutes)
    return donnees
 
def vider_cache_choix():
    """À appeler après une modification des communes, cultures ou horizons."""
    _cache_choix["donnees"] = None
 
def calculer_projection(code_insee, id_culture, id_temps, proprietaire):
    """Calcule la projection, l'enregistre et retourne les données à afficher."""
    session = Session()
    try:
        commune = session.query(Dim_commune).where(Dim_commune.code_insee == code_insee).first()
        culture = session.query(Dim_culture).where(Dim_culture.id_culture == id_culture).first()
        horizon = session.query(Dim_temps).where(Dim_temps.id_temps == id_temps).first()
 
        if commune is None or culture is None or horizon is None:
            raise Exception("Les paramètres renseignés sont incorrects")

        criteres = {
            "code_insee": commune.code_insee,
            "id_temps": horizon.id_temps,
            "id_culture": culture.id_culture,
            "id_modele": 1,  # TODO
        }
        # On cherche en base avant tout appel API ou calcul
        indicateur = session.query(Fact_indicateur).filter_by(**criteres).first()
 
        try:
            if indicateur is None:
                indicateur = _creer_indicateur(session, criteres, commune, culture, horizon)
            _enregistrer_consultation(session, proprietaire, indicateur.id_indicateur)
            session.commit()
        except SQLAlchemyError as e:
            session.rollback()
            raise ErreurEnregistrement(str(e)) from e
 
        return {
            "commune": commune,
            "culture": culture,
            "horizon": horizon,
            "statut_culture": indicateur.verdict,
            "moyenne_gel_passe": indicateur.nb_jour_gel_passe,
            "moyenne_gel_horizon": indicateur.nb_jours_gel,
            "moyenne_stress_passe": indicateur.nb_jours_stress_thermique_passe,
            "moyenne_stress_horizon": indicateur.nb_jours_stress_thermique,
            "moyenne_gdd_passe": indicateur.gdd_passe,
            "moyenne_gdd_horizon": indicateur.gdd,
        }
    finally:
        session.close()
 
 
def _creer_indicateur(session, criteres, commune, culture, horizon):
    """Appelle l'API, calcule les indicateurs et les ajoute en base."""
    meteo = recuperer_meteo(commune, horizon)
    seuil_gel = culture.seuil_gel_c
    seuil_stress = culture.seuil_stress_thermique_c
    t_base_c = culture.t_base_c
 
    indicateur = Fact_indicateur(
        **criteres,
        nb_jour_gel_passe=calculer_moyenne_gel_annuel(meteo["tmin_passe"], seuil_gel),
        nb_jours_gel=calculer_moyenne_gel_annuel(meteo["tmin"], seuil_gel),
        gdd_passe=calculer_moyenne_gdd_annuel(meteo["tmoy_passe"], t_base_c),
        gdd=calculer_moyenne_gdd_annuel(meteo["tmoy"], t_base_c),
        nb_jours_stress_thermique_passe=calculer_moyenne_stress_annuel(meteo["tmax_passe"], seuil_stress),
        nb_jours_stress_thermique=calculer_moyenne_stress_annuel(meteo["tmax"], seuil_stress),
        bilan_hydrique_passe=calculer_moyenne_bilan_hydrique_annuel(meteo["eau_passe"])
        bilan_hydrique=calculer_moyenne_bilan_hydrique_annuel(meteo["eau"])
        verdict=determiner_statut_culture(),
    )
    session.add(indicateur)
    session.flush()
    return indicateur
 
 
def _enregistrer_consultation(session, proprietaire, id_indicateur):
    """Relie l'indicateur à l'utilisateur ou au visiteur, sans doublon."""
    criteres = {"id_indicateur": id_indicateur, **proprietaire}
    if session.query(Consultation).filter_by(**criteres).first() is None:
        session.add(Consultation(**criteres))
 
 
def recuperer_historique(proprietaire):
    """Retourne les données nécessaires à la page d'historique."""
    session = Session()
    try:
        return {
            "liste_fact_indicateur": (
                session.query(Fact_indicateur)
                .join(Consultation, Consultation.id_indicateur == Fact_indicateur.id_indicateur)
                .filter_by(**proprietaire)
                .all()
            ),
            "liste_communes": session.query(Dim_commune.code_insee, Dim_commune.nom_commune).all(),
            "liste_horizon": session.query(Dim_temps.id_temps, Dim_temps.annee_horizon).all(),
            "liste_culture": session.query(Dim_culture.id_culture, Dim_culture.nom_culture).all(),
            "liste_modele": session.query(Dim_modele.id_modele, Dim_modele.nom_modele).all(),
        }
    finally:
        session.close()
 
 
def supprimer_indicateurs(proprietaire, anonymes_seulement=False):
    """Supprime les consultations du propriétaire ; les indicateurs restent."""
    session = Session()
    try:
        requete = session.query(Consultation).filter_by(**proprietaire)
        if anonymes_seulement:
            requete = requete.filter(Consultation.identifiant.is_(None))
        requete.delete(synchronize_session=False)
        session.commit()
    finally:
        session.close()
 