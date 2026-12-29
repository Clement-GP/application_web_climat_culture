def verifier_maturite(gdd, gdd_maturite):
    if gdd is None or gdd_maturite is None:
        return None

    return gdd >= gdd_maturite

print(verifier_maturite(1400, 1600))
print(verifier_maturite(1800, 1600))
print(verifier_maturite(1600, 1600))