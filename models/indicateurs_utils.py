"""
Logique métier et accès aux données des indicateurs climatiques.
Ce module ne dépend pas de Flask : le propriétaire des recherches lui est
passé en paramètre.
"""
import time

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


STRESS_RATIO_MAX = 1.5
STRESS_HAUSSE_MIN_J = 5
TOPT_BAISSE_MAX = 0.30


def _futur_corrige(resultats, nom):
    """Futur corrigé d'un indicateur (méthode des anomalies), ou None si une valeur manque."""
    reel = resultats[f"moyenne_{nom}_reel"]
    passe = resultats[f"moyenne_{nom}_passe"]
    horizon = resultats[f"moyenne_{nom}_horizon"]
    if reel is None or passe is None or horizon is None:
        return None
    return max(0, reel + horizon - passe)


def determiner_statut_culture(culture, resultats):
    """Retourne "viable", "menacee" ou "non_viable" (None si rien n'est évaluable).

    Critères critiques (2 points) : GDD sous le seuil de maturité, pluie sous
    le besoin en eau. Critères secondaires (1 point) : forte hausse des jours
    de stress thermique, forte baisse des jours à température optimale.
    Score 0 : viable ; 1 à 2 : menacée ; 3 et plus : non viable.
    """
    score = 0
    evalues = 0

    gdd = _futur_corrige(resultats, "gdd")
    if gdd is not None and culture.gdd_maturite_cj is not None:
        evalues += 1
        if gdd < culture.gdd_maturite_cj:
            score += 2

    eau = _futur_corrige(resultats, "bilan_hyd")
    if eau is not None and culture.besoin_eau_mm is not None:
        evalues += 1
        if eau < culture.besoin_eau_mm:
            score += 2

    stress = _futur_corrige(resultats, "stress")
    reel_stress = resultats["moyenne_stress_reel"]
    if stress is not None:
        evalues += 1
        if stress - reel_stress >= STRESS_HAUSSE_MIN_J and stress > reel_stress * STRESS_RATIO_MAX:
            score += 1

    topt = _futur_corrige(resultats, "topt")
    reel_topt = resultats["moyenne_topt_reel"]
    if topt is not None:
        evalues += 1
        if topt < reel_topt * (1 - TOPT_BAISSE_MAX):
            score += 1

    if evalues == 0:
        return None
    if score == 0:
        return "viable"
    return "menacee" if score <= 2 else "non_viable"


def recuperer_meteo(commune, horizon, modele=None):
    """Récupère les 4 séries d'une période. modele=None : données réelles (archive)."""
    args = (
        commune.latitude, commune.longitude,
        str(horizon.date_debut), str(horizon.date_fin),
    )
    options = {"archive": True} if modele is None else {"modele": modele.nom_modele}

    meteo = {}
    for nom, methode, cle in (
        ("tmin", clientAPI.recuperer_tmin, "t_min"),
        ("tmax", clientAPI.recuperer_tmax, "t_max"),
        ("tmoy", clientAPI.recuperer_tmoy, "t_moy"),
        ("eau", clientAPI.recuperer_eau, "precip"),
    ):
        serie = methode(*args, **options)
        # Une série vide donnerait un faux "0" et fausserait les moyennes
        if all(valeur is None for valeur in serie[cle]):
            source = modele.nom_modele if modele else "archive"
            raise ValueError(f"Aucune valeur '{cle}' pour {source}")
        meteo[nom] = serie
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
    session = Session()
    try:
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

        noms_modeles = {m.id_modele: m.nom_modele for m in modeles}

        try:
            # Passé : données réelles (None) + chaque modèle. Futur : chaque modèle.
            combi_passe, lignes_passe = _completer_combinaison(
                session, commune, culture, passe, [None, *modeles]
            )
            combi_futur, lignes_futur = _completer_combinaison(
                session, commune, culture, horizon, modeles
            )
            _enregistrer_consultation(session, proprietaire, combi_futur.id_combinaison)
            resultats = _resumer(lignes_passe, lignes_futur, noms_modeles)
            session.commit()
        except SQLAlchemyError as e:
            session.rollback()
            raise ErreurEnregistrement(str(e)) from e

        for objet in (commune, culture, horizon):
            session.refresh(objet)  # restent lisibles après la fermeture

        return {
            "commune": commune,
            "culture": culture,
            "horizon": horizon,
            "statut_culture": determiner_statut_culture(culture, resultats),
            **resultats,
        }
    finally:
        session.close()


def _completer_combinaison(session, commune, culture, periode, modeles):
    """Retourne la combinaison et ses indicateurs, en créant ce qui manque."""
    criteres = {
        "code_insee": commune.code_insee,
        "id_temps": periode.id_temps,
        "id_culture": culture.id_culture,
    }
    combinaison = session.query(Fact_combinaison).filter_by(**criteres).first()
    if combinaison is None:
        combinaison = Fact_combinaison(**criteres)
        session.add(combinaison)
        session.flush()  # attribue id_combinaison

    lignes = session.query(Fact_indicateur).filter_by(
        id_combinaison=combinaison.id_combinaison
    ).all()
    deja_calcules = {ligne.id_modele for ligne in lignes}

    for modele in modeles:
        id_modele = None if modele is None else modele.id_modele
        if id_modele in deja_calcules:
            continue
        meteo = recuperer_meteo(commune, periode, modele)
        ligne = Fact_indicateur(
            id_combinaison=combinaison.id_combinaison,
            id_modele=id_modele,
            nb_jours_gel=calculer_moyenne_gel_annuel(meteo["tmin"], culture.seuil_gel_c),
            gdd=calculer_moyenne_gdd_annuel(meteo["tmoy"], culture.t_base_c),
            nb_jours_stress_thermique=calculer_moyenne_stress_annuel(
                meteo["tmax"], culture.seuil_stress_thermique_c
            ),
            nb_jours_topt=calculer_moyenne_topt_annuel(
                meteo["tmoy"], culture.t_opt_min_c, culture.t_opt_max_c
            ),
            bilan_hydrique=calculer_moyenne_pluie_annuelle(meteo["eau"]),
        )
        session.add(ligne)
        lignes.append(ligne)

    session.flush()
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


def _enregistrer_consultation(session, proprietaire, id_combinaison):
    """Relie la combinaison à l'utilisateur ou au visiteur, sans doublon."""
    criteres = {"id_combinaison": id_combinaison, **proprietaire}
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
                id_culture=futur.id_culture,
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
                "id_culture": futur.id_culture,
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


def actualiser_indicateurs(code_insee, id_culture, id_temps):
    """Supprime les lignes de `fact_indicateur` liées à une projection pour forcer leur recalcul."""
    session = Session()
    try:
        combinaisons = session.query(Fact_combinaison).filter(
            Fact_combinaison.code_insee == code_insee,
            Fact_combinaison.id_culture == id_culture,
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