"""
Module utilitaire pour le calcul des indicateurs climatiques.
Ce module contient des fonctions utilitaires pour calculer des indicateurs climatiques à partir de données
"""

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