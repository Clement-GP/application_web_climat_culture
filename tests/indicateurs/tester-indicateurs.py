import csv
import sys

def charger_culture(chemin_referentiel, nom_culture):
    """Lit dynamiquement les seuils et la source d'une culture depuis referentiel-cultures.csv."""
    with open(chemin_referentiel, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row['nom'].strip().lower() == nom_culture.strip().lower():
                return {
                    'nom': row['nom'],
                    't_base_c': float(row['t_base_c']),
                    'seuil_gel_c': float(row['seuil_gel_c']),
                    'seuil_stress_thermique_c': float(row['seuil_stress_thermique_c']),
                    'source': row['source'],
                }
    raise ValueError(f"Culture '{nom_culture}' introuvable dans {chemin_referentiel}")

def calculer_indicateurs(source_series, params_culture):
    """Calcule les indicateurs cumulés sur la période fournie (1 ligne = 1 jour)."""
    total_gdd = 0.0
    total_jours_gel = 0
    total_jours_stress = 0
    total_precip = 0.0
    jours_ignores = 0

    if isinstance(source_series, str):
        f = open(source_series, mode='r', encoding='utf-8')
        reader = csv.DictReader(f)
    else:
        f = None
        reader = source_series

    try:
        for row in reader:
            #Gestion des valeurs manquantes
            if row['t_min'] == '' or row['t_max'] == '' or row['precip'] == '':
                jours_ignores += 1
                continue

            t_min = float(row['t_min'])
            t_max = float(row['t_max'])
            precip = float(row['precip'])

            #Rejet des valeurs aberrantes (choix de bornes [-50, 60] °C et cohérence min <= max)
            if not (-50.0 <= t_min <= 60.0) or not (-50.0 <= t_max <= 60.0) or t_min > t_max:
                jours_ignores += 1
                continue

            #Calcul du GDD journalier (avec plafonnement éventuel selon la culture)
            t_moy_calc = (t_min + t_max) / 2.0
            total_gdd += max(t_moy_calc - params_culture['t_base_c'], 0.0)

            #jours de gel et de stress thermique (<= et >= car je considère que le seuil est inclusif)
            if t_min <= params_culture['seuil_gel_c']:
                total_jours_gel += 1

            if t_max >= params_culture['seuil_stress_thermique_c']:
                total_jours_stress += 1

            #Cumul des précipitations
            total_precip += precip
    finally:
        if f is not None:
            f.close()

    return {
        'gdd': total_gdd,
        'jours_gel': total_jours_gel,
        'jours_stress': total_jours_stress,
        'precip': total_precip,
        'jours_ignores': jours_ignores
    }

def verifier_test(resultats, attendus):
    """Compare les résultats calculés aux valeurs attendues à la main avec tolérance flottante."""
    print("-------Vérification des calculs des indicateurs par rapport aux valeurs attendues -------")
    print(f"GDD : {resultats['gdd']:.2f} (attendu : {attendus['gdd']:.2f})")
    print(f"Jours de gel : {resultats['jours_gel']} (attendu : {attendus['jours_gel']})")
    print(f"Jours stress : {resultats['jours_stress']} (attendu : {attendus['jours_stress']})")
    print(f"Pluie cumulée : {resultats['precip']:.2f} mm (attendu : {attendus['precip']:.2f} mm)")
    print(f"Jours ignorés : {resultats['jours_ignores']} (attendu : {attendus['jours_ignores']})")

    succes = (
        abs(resultats['gdd'] - attendus['gdd']) < 0.01
        and resultats['jours_gel'] == attendus['jours_gel']
        and resultats['jours_stress'] == attendus['jours_stress']
        and abs(resultats['precip'] - attendus['precip']) < 0.01
        and resultats['jours_ignores'] == attendus['jours_ignores']
    )

    if succes:
        print("Succès : les résultats sont conformes aux attentes\n")
    else:
        print("Echec : écart détecté avec le calcul manuel")
    return succes

if __name__ == '__main__':
    FICHIER_REF = 'referentiel-cultures.csv'
    FICHIER_SERIES = 'series-exemple.csv'

    #récupération des ligne de l'année 2046 pour le test avec l'année sans gel
    with open(FICHIER_SERIES, mode='r', encoding='utf-8') as f:
        lignes_2046 = [row for row in csv.DictReader(f) if row['date'].startswith('2046')]

    mais = charger_culture(FICHIER_REF, 'Maïs grain')
    print(f"\nCulture 1 chargée : {mais['nom']} | Source : {mais['source']}")
    print(f"Seuils appliqués  : t_base={mais['t_base_c']}°C | gel<={mais['seuil_gel_c']}°C | stress>={mais['seuil_stress_thermique_c']}°C")

    res_mais_global = calculer_indicateurs(FICHIER_SERIES, mais)
    attendu_mais_global = {
        'gdd': 5549.55,
        'jours_gel': 2,
        'jours_stress': 2,
        'precip': 1888.50,
        'jours_ignores': 2
    }
    test1 = verifier_test(res_mais_global, attendu_mais_global)

    res_mais_2046 = calculer_indicateurs(lignes_2046, mais)
    attendu_mais_2046 = {
        'gdd': 2779.25,
        'jours_gel': 0,
        'jours_stress': 0,
        'precip': 989.50,
        'jours_ignores': 0
    }
    test2 = verifier_test(res_mais_2046, attendu_mais_2046)

    ble = charger_culture(FICHIER_REF, 'Blé tendre hiver')
    print(f"\nCulture 2 chargée : {ble['nom']} | Source : {ble['source']}")
    print(f"Seuils appliqués  : t_base={ble['t_base_c']}°C | gel<={ble['seuil_gel_c']}°C | stress>={ble['seuil_stress_thermique_c']}°C")

    res_ble_global = calculer_indicateurs(FICHIER_SERIES, ble)
    attendu_ble_global = {
        'gdd': 9877.35,
        'jours_gel': 0,
        'jours_stress': 32,
        'precip': 1888.50,
        'jours_ignores': 2
    }
    test3 = verifier_test(res_ble_global, attendu_ble_global)

    res_ble_2046 = calculer_indicateurs(lignes_2046, ble)
    attendu_ble_2046 = {
        'gdd': 4951.50,
        'jours_gel': 0,
        'jours_stress': 17,
        'precip': 989.50,
        'jours_ignores': 0
    }
    test4 = verifier_test(res_ble_2046, attendu_ble_2046)

    if not (test1 and test2 and test3 and test4):
        sys.exit(1)
    sys.exit(0)
