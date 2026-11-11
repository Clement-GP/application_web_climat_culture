import json
import os

FICHIER_CACHE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "cache_climat.json"
)


def charger_cache():
    if os.path.exists(FICHIER_CACHE):
        try:
            with open(FICHIER_CACHE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (ValueError, OSError):
            return {}

    return {}


def sauvegarder_cache(cache):
    with open(FICHIER_CACHE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=4)


def creer_cle(lat, lon, modeles, debut, fin, variables):
    return json.dumps(
        {
            "latitude": lat,
            "longitude": lon,
            "modeles": modeles,
            "debut": debut,
            "fin": fin,
            "variables": variables,
        },
        sort_keys=True,
    )
