def verifier_maturite(gdd, gdd_maturite):
    if gdd is None or gdd_maturite is None:
        return None

    return gdd >= gdd_maturite

def verifier_risque_gel(nb_jours_gel, max_jours_gel):
    if nb_jours_gel is None or max_jours_gel is None:
        return None

    return nb_jours_gel <= max_jours_gel

def verifier_stress_thermique(nb_jours_stress, max_jours_stress):
    if nb_jours_stress is None or max_jours_stress is None:
        return None

    return nb_jours_stress <= max_jours_stress

print("Test des fonctions de vérification de la maturité :")
print(verifier_maturite(1400, 1600))
print(verifier_maturite(1800, 1600))
print(verifier_maturite(1600, 1600))

print("Test des fonctions de vérification du risque de gel :")
print(verifier_risque_gel(5, 10))
print(verifier_risque_gel(15, 10))
print(verifier_risque_gel(10, 10))

print("Test des fonctions de vérification du stress thermique :")
print(verifier_stress_thermique(12, 20))
print(verifier_stress_thermique(30, 20))
print(verifier_stress_thermique(20, 20))
print(verifier_stress_thermique(None, 20))