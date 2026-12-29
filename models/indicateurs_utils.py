"""
Logique métier et accès aux données des indicateurs climatiques.
Ce module ne dépend pas de Flask : le propriétaire des recherches lui est
passé en paramètre.
"""
import time
import math 
from datetime import date

from sqlalchemy.dialects.mysql import insert
from sqlalchemy.exc import SQLAlchemyError

from models.db import Session
from models.dimension import (
    Dim_commune, Dim_culture, Dim_temps, Dim_modele,
    Fact_indicateur, Fact_combinaison, Fact_historique,
)
from services.openMeteoAPI import OpenMeteoClient
from services.cachedOpenMeteoAPI import CachedOpenMeteoClient


ID_TEMPS_PASSE = 1

# Liste des indicateurs
INDICATEURS = {
    "gel": "nb_jours_gel",
    "stress": "nb_jours_stress_thermique",
    "gdd": "gdd",
    "topt": "nb_jours_topt",
    "bilan_hyd": "bilan_hydrique",
}

clientAPI = CachedOpenMeteoClient(
    OpenMeteoClient(),
    duree_vie_seconde=300
)


class ErreurEnregistrement(Exception):
    """Échec de la sauvegarde d'un indicateur."""


def corriger_par_anomalie(
    reel_passe, modele_passe, modele_horizon,
    autoriser_negatif=False
):
    """Applique la correction additive par anomalies."""

    resultat = reel_passe + (modele_horizon - modele_passe)

    if autoriser_negatif:
        return resultat

    return max(0, resultat)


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


def calculer_moyenne_topt_annuel(donnees_tmean, t_opt_min_c, t_opt_max_c):
    if not donnees_tmean or "date" not in donnees_tmean or "t_moy" not in donnees_tmean:
        return 0
    par_annee = {}
    t_opt_min = float(t_opt_min_c)
    t_opt_max = float(t_opt_max_c)
    for date_jour, t_moy in zip(donnees_tmean["date"], donnees_tmean["t_moy"]):
        annee = str(date_jour)[:4]
        par_annee.setdefault(annee, 0)
        if t_moy is not None and t_opt_min <= t_moy <= t_opt_max:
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


def calculer_moyenne_pluie_annuelle(donnees_eau):
    """Pluie annuelle moyenne en mm : somme des précipitations par année."""
    if not donnees_eau or "date" not in donnees_eau or "precip" not in donnees_eau:
        return 0
    par_annee = {}
    for date_jour, precip in zip(donnees_eau["date"], donnees_eau["precip"]):
        if precip is None:
            continue
        annee = str(date_jour)[:4]
        par_annee[annee] = par_annee.get(annee, 0) + float(precip)
    if not par_annee:
        return 0
    return round(sum(par_annee.values()) / len(par_annee), 2)

def calculer_rayonnement_solaire(latitude, date_jour):
    jour = date.fromisoformat(str(date_jour)).timetuple().tm_yday
    phi = math.radians(latitude)

    dr = 1 + 0.033 * math.cos(2 * math.pi * jour / 365)

    delta = 0.409 * math.sin(
        2 * math.pi * jour / 365 - 1.39
    )

    angle = -math.tan(phi) * math.tan(delta)
    ws = math.acos(max(-1, min(1, angle)))

    ra = (24 * 60 / math.pi) * 0.0820 * dr * (
        ws * math.sin(phi) * math.sin(delta)
        + math.cos(phi) * math.cos(delta) * math.sin(ws)
    )

    return ra

def calculer_et0(tmin, tmax, tmoy, latitude, date_jour):
    if None in (tmin, tmax, tmoy):
        return None

    ra = calculer_rayonnement_solaire(latitude, date_jour)

    amplitude = float(tmax) - float(tmin)

    if amplitude < 0:
        return None

    et0 = (
        0.0023
        * (float(tmoy) + 17.8)
        * math.sqrt(amplitude)
        * ra
        * 0.408
    )

    return max(0, et0)

def calculer_moyenne_bilan_hydrique_annuel(meteo, latitude):
    par_annee = {}

    dates = meteo["eau"]["date"]

    if not dates:
        raise ValueError("Aucune donnée météorologique")

    for i, date_jour in enumerate(dates):
        precip = meteo["eau"]["precip"][i]
        tmin = meteo["tmin"]["t_min"][i]
        tmax = meteo["tmax"]["t_max"][i]
        tmoy = meteo["tmoy"]["t_moy"][i]

        et0 = calculer_et0(
            tmin, tmax, tmoy, latitude, date_jour
        )

        if precip is None or et0 is None:
            raise ValueError("Données hydriques incomplètes")

        bilan = float(precip) - et0

        annee = str(date_jour)[:4]

        par_annee[annee] = (
            par_annee.get(annee, 0) + bilan
        )

    return round(
        sum(par_annee.values()) / len(par_annee), 2
    )

# Correspondance facile à modifier : {nom interne: (variable Open-Meteo, clé de sortie)}
VARIABLES_METEO = {
    "tmin": ("temperature_2m_min", "t_min"),
    "tmax": ("temperature_2m_max", "t_max"),
    "tmoy": ("temperature_2m_mean", "t_moy"),
    "eau": ("precipitation_sum", "precip"),
}


def recuperer_meteo(commune, horizon, modele=None):
    """Récupère toutes les séries d'une période en un seul appel API.

    modele=None : données réelles (archive).
    """
    archive = modele is None
    source = "archive" if archive else modele.nom_modele
    nom_modele = clientAPI.MODELE_ARCHIVE if archive else modele.nom_modele
    base_url = clientAPI.ARCHIVE_URL if archive else clientAPI.BASE_URL

    params = {
        "latitude": commune.latitude,
        "longitude": commune.longitude,
        "start_date": str(horizon.date_debut),
        "end_date": str(horizon.date_fin),
        "models": nom_modele,
        "daily": ",".join(variable for variable, _ in VARIABLES_METEO.values()),
    }

    donnees = clientAPI.requete(params, base_url)
    daily = donnees.get("daily")
    if not isinstance(daily, dict) or not daily.get("time"):
        raise ValueError(f"Aucune donnée journalière retournée pour {source}")

    dates = daily["time"]
    meteo = {}
    for nom, (variable, cle) in VARIABLES_METEO.items():
        valeurs = daily.get(variable, [])
        if len(dates) != len(valeurs):
            raise ValueError(f"Données incohérentes pour '{variable}' ({source})")
        # Une série vide donnerait un faux "0" et fausserait les moyennes
        if all(valeur is None for valeur in valeurs):
            raise ValueError(f"Aucune valeur '{cle}' pour {source}")
        meteo[nom] = {"date": dates, cle: valeurs}
    return meteo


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
            "liste_horizons": session.query(Dim_temps)
            .where(Dim_temps.id_temps != ID_TEMPS_PASSE).all(),
        }
    finally:
        session.close()

    _cache_choix["donnees"] = donnees
    _cache_choix["expiration"] = time.monotonic() + 600  # secondes (10 minutes)
    return donnees


def vider_cache_choix():
    """À appeler après une modification des communes, cultures ou horizons."""
    _cache_choix["donnees"] = None


def calculer_projection(code_insee, id_culture, id_temps, proprietaire):
    """Calcule ou relit la projection, l'enregistre et retourne les valeurs."""
    # Un second essai couvre le cas où des indicateurs sont supprimés
    # (actualisation) pendant que les appels réseau sont en cours.
    for _ in range(2):
        contexte = _lire_contexte(code_insee, id_culture, id_temps)
        calculs = _calculer_manquants(contexte)
        resultats = _ecrire_projection(contexte, calculs, proprietaire)
        if resultats is not None:
            return {
                "commune": contexte["commune"],
                "culture": contexte["culture"],
                "horizon": contexte["horizon"],
                **resultats,
            }
    raise ErreurEnregistrement("Données modifiées pendant le calcul, veuillez réessayer.")


def _lire_contexte(code_insee, id_culture, id_temps):
    """Récupère les paramètres et liste des indicateurs à calculer."""
    with Session() as session:
        commune = session.query(Dim_commune).filter_by(code_insee=code_insee).first()
        culture = session.query(Dim_culture).filter_by(id_culture=id_culture).first()
        horizon = session.query(Dim_temps).filter_by(id_temps=id_temps).first()
        passe = session.query(Dim_temps).filter_by(id_temps=ID_TEMPS_PASSE).first()
        modeles = session.query(Dim_modele).all()

        if (commune is None or culture is None or horizon is None
                or horizon.id_temps == ID_TEMPS_PASSE):
            raise ValueError("Les paramètres renseignés sont incorrects")
        if passe is None or not modeles:
            raise ValueError("La période passée ou les modèles manquent en base")

        manquants = []
        # Passé : données réelles (None) + chaque modèle. Futur : chaque modèle.
        for periode, attendus in ((passe, [None, *modeles]), (horizon, modeles)):
            deja_calcules = {
                id_modele for (id_modele,) in session.query(Fact_indicateur.id_modele)
                .join(Fact_combinaison,
                      Fact_combinaison.id_combinaison == Fact_indicateur.id_combinaison)
                .filter(Fact_combinaison.code_insee == commune.code_insee,
                        Fact_combinaison.id_temps == periode.id_temps)
            }
            manquants += [
                (periode, modele) for modele in attendus
                if (None if modele is None else modele.id_modele) not in deja_calcules
            ]

    # Les objets sont détachés mais leurs colonnes, déjà chargées, restent lisibles.
    return {
        "commune": commune,
        "culture": culture,
        "horizon": horizon,
        "passe": passe,
        "modeles": modeles,
        "manquants": manquants,
    }


def _calculer_manquants(contexte):
    """Appelle l'API et calcule les indicateurs"""
    culture = contexte["culture"]
    calculs = {}
    for periode, modele in contexte["manquants"]:
        meteo = recuperer_meteo(contexte["commune"], periode, modele)
        id_modele = None if modele is None else modele.id_modele
        calculs[(periode.id_temps, id_modele)] = {
            "nb_jours_gel": calculer_moyenne_gel_annuel(meteo["tmin"], culture.seuil_gel_c),
            "gdd": calculer_moyenne_gdd_annuel(meteo["tmoy"], culture.t_base_c),
            "nb_jours_stress_thermique": calculer_moyenne_stress_annuel(
                meteo["tmax"], culture.seuil_stress_thermique_c
            ),
            "nb_jours_topt": calculer_moyenne_topt_annuel(
                meteo["tmoy"], culture.t_opt_min_c, culture.t_opt_max_c
            ),
            "bilan_hydrique": calculer_moyenne_bilan_hydrique_annuel(
                meteo, contexte["commune"].latitude
            ),
        }
    return calculs


def _ecrire_projection(contexte, calculs, proprietaire):
    """Enregistre et prépare le résultat"""
    commune, culture = contexte["commune"], contexte["culture"]
    horizon, passe = contexte["horizon"], contexte["passe"]
    modeles = contexte["modeles"]

    try:
        with Session.begin() as session:  # commit, ou rollback si exception
            # Les deux combinaisons sont verrouillées avant toute lecture, toujours
            # dans le même ordre : deux requêtes identiques passent l'une après l'autre.
            for periode in (passe, horizon):
                _verrouiller_combinaison(session, commune.code_insee, periode.id_temps)

            combi_passe, lignes_passe = _completer_combinaison(
                session, commune, passe, [None, *modeles], calculs
            )
            combi_futur, lignes_futur = _completer_combinaison(
                session, commune, horizon, modeles, calculs
            )
            if lignes_passe is None or lignes_futur is None:
                session.rollback()
                return None

            _enregistrer_consultation(
                session, proprietaire, combi_futur.id_combinaison, culture.id_culture
            )
            return _resumer(
                lignes_passe, lignes_futur,
                {m.id_modele: m.nom_modele for m in modeles},
            )
    except SQLAlchemyError as e:
        raise ErreurEnregistrement(str(e)) from e


def _verrouiller_combinaison(session, code_insee, id_temps):
    """Crée la combinaison si besoin et la verrouille jusqu'à la fin de la transaction."""
    requete = insert(Fact_combinaison).values(code_insee=code_insee, id_temps=id_temps)
    session.execute(requete.on_duplicate_key_update(id_temps=requete.inserted.id_temps))


def _completer_combinaison(session, commune, periode, modeles, calculs):
    """Ajoute les indicateurs encore absents. Lignes = None s'il en manque un."""
    combinaison = session.query(Fact_combinaison).filter_by(
        code_insee=commune.code_insee, id_temps=periode.id_temps
    ).one()
    lignes = session.query(Fact_indicateur).filter_by(
        id_combinaison=combinaison.id_combinaison
    ).all()
    deja_calcules = {ligne.id_modele for ligne in lignes}

    for modele in modeles:
        id_modele = None if modele is None else modele.id_modele
        if id_modele in deja_calcules:
            continue  # une autre requête l'a enregistré entre-temps
        valeurs = calculs.get((periode.id_temps, id_modele))
        if valeurs is None:
            return combinaison, None
        ligne = Fact_indicateur(
            id_combinaison=combinaison.id_combinaison, id_modele=id_modele, **valeurs
        )
        session.add(ligne)
        lignes.append(ligne)

    return combinaison, lignes


def _resumer(lignes_passe, lignes_futur, noms_modeles):
    """Pour chaque indicateur : réel passé, moyenne des modèles (passé et
    futur) et détail par modèle (clé `modeles_<indicateur>`)."""
    reel = next((l for l in lignes_passe if l.id_modele is None), None)
    modeles_passe = [l for l in lignes_passe if l.id_modele is not None]
    futur_par_modele = {l.id_modele: l for l in lignes_futur if l.id_modele is not None}

    def moyenne(lignes, colonne):
        lignes = list(lignes)
        if not lignes:
            return None
        return round(sum(getattr(l, colonne) for l in lignes) / len(lignes), 2)

    resultats = {}
    for nom, colonne in INDICATEURS.items():
        resultats[f"moyenne_{nom}_reel"] = getattr(reel, colonne) if reel else None
        resultats[f"moyenne_{nom}_passe"] = moyenne(modeles_passe, colonne)
        resultats[f"moyenne_{nom}_horizon"] = moyenne(futur_par_modele.values(), colonne)
        # Détail par modèle (passé et futur appariés sur le même modèle)
        resultats[f"modeles_{nom}"] = [
            {
                "nom": noms_modeles.get(p.id_modele, str(p.id_modele)),
                "passe": getattr(p, colonne),
                "horizon": getattr(futur_par_modele[p.id_modele], colonne),
            }
            for p in modeles_passe if p.id_modele in futur_par_modele
        ]
    return resultats


def _enregistrer_consultation(session, proprietaire, id_combinaison, id_culture):
    """Relie la combinaison et la culture à l'utilisateur ou au visiteur, sans doublon."""
    criteres = {
        "id_combinaison": id_combinaison,
        "id_culture": id_culture,
        **proprietaire,
    }
    if session.query(Fact_historique).filter_by(**criteres).first() is None:
        session.add(Fact_historique(**criteres))


def recuperer_historique(proprietaire):
    """Retourne les données nécessaires à la page d'historique."""
    session = Session()
    try:
        noms_modeles = dict(
            session.query(Dim_modele.id_modele, Dim_modele.nom_modele).all()
        )
        consultations = session.query(Fact_historique).filter_by(**proprietaire).all()
        historique = []
        for consultation in consultations:
            futur = session.query(Fact_combinaison).filter_by(
                id_combinaison=consultation.id_combinaison
            ).one()
            passe = session.query(Fact_combinaison).filter_by(
                code_insee=futur.code_insee,
                id_temps=ID_TEMPS_PASSE,
            ).first()
            lignes = {
                combi.id_combinaison: session.query(Fact_indicateur)
                .filter_by(id_combinaison=combi.id_combinaison).all()
                for combi in (passe, futur) if combi is not None
            }
            historique.append({
                "code_insee": futur.code_insee,
                "id_temps": futur.id_temps,
                "id_culture": consultation.id_culture,
                **_resumer(
                    lignes[passe.id_combinaison] if passe else [],
                    lignes[futur.id_combinaison],
                    noms_modeles,
                ),
            })

        return {
            "liste_fact_indicateur": historique,
            "liste_communes": session.query(Dim_commune.code_insee, Dim_commune.nom_commune).all(),
            "liste_horizon": session.query(Dim_temps.id_temps, Dim_temps.annee_horizon).all(),
            "liste_culture": session.query(Dim_culture.id_culture, Dim_culture.nom_culture).all(),
            "liste_modele": session.query(Dim_modele.id_modele, Dim_modele.nom_modele).all(),
        }
    finally:
        session.close()


def actualiser_indicateurs(code_insee, id_temps):
    """Supprime les lignes de `fact_indicateur` liées à une combinaison pour forcer leur recalcul."""
    session = Session()
    try:
        combinaisons = session.query(Fact_combinaison).filter(
            Fact_combinaison.code_insee == code_insee,
            Fact_combinaison.id_temps.in_([ID_TEMPS_PASSE, id_temps]),
        ).all()

        ids_combinaisons = [c.id_combinaison for c in combinaisons]
        if ids_combinaisons:
            session.query(Fact_indicateur).filter(
                Fact_indicateur.id_combinaison.in_(ids_combinaisons)
            ).delete(synchronize_session=False)
            session.commit()

        if hasattr(clientAPI, "vider_cache"):
            clientAPI.vider_cache()
    except SQLAlchemyError as e:
        session.rollback()
        raise ErreurEnregistrement(str(e)) from e
    finally:
        session.close()


def supprimer_indicateurs(proprietaire, anonymes_seulement=False):
    """Supprime les consultations du propriétaire ; les indicateurs restent."""
    session = Session()
    try:
        requete = session.query(Fact_historique).filter_by(**proprietaire)
        if anonymes_seulement:
            requete = requete.filter(Fact_historique.identifiant.is_(None))
        requete.delete(synchronize_session=False)
        session.commit()
    finally:
        session.close()

if __name__ == "__main__":
    print(corriger_par_anomalie(-50, -80, -200))

    print(corriger_par_anomalie(
        -50, -80, -200, autoriser_negatif=True
    ))