def verifier_maturite(gdd, gdd_maturite):
    if gdd is None or gdd_maturite is None:
        return None

    return gdd >= gdd_maturite

def verifier_risque_gel(nb_jours_gel, max_jours_gel):
    if nb_jours_gel is None or max_jours_gel is None:
        return None

    return nb_jours_gel <= max_jours_gel

print(verifier_maturite(1400, 1600))
print(verifier_maturite(1800, 1600))
print(verifier_maturite(1600, 1600))

print(verifier_risque_gel(5, 10))
print(verifier_risque_gel(15, 10))
print(verifier_risque_gel(10, 10))